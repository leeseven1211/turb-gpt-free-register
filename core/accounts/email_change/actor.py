"""关闭换绑协议会话及持有的认证资源。"""
from __future__ import annotations

import logging
from contextlib import nullcontext
from typing import TYPE_CHECKING, Mapping

from core.operations import task_gateway

if TYPE_CHECKING:
    from core.auth.protocol.session import BrowserSession

logger = logging.getLogger('core.email_change_service')


def _close_protocol_session(session: BrowserSession | None) -> None:
    if session is None:
        return
    transport = getattr(session, "session", None)
    close = getattr(transport, "close", None)
    if callable(close):
        close()


class _EmailChangeCleanup:
    """Own the original actor handles until their closure is confirmed."""

    before_transition = True

    def __init__(self, *, domain=None) -> None:
        self.domain = domain
        self.session = None
        self.route = None
        self.auth_stack = None
        self.target_auth = None
        self.writeback_confirmed = False
        self._session_closed = False
        self._route_released = False
        self._auth_closed = False
        self._auth_result_set = False
        self._auth_stack_unwound = False
        self._sessions = []
        self._closed_sessions: set[int] = set()
        self.release_confirmed = False

    def observe_session(self, session) -> None:
        if session is not None and all(existing is not session for existing in self._sessions):
            self._sessions.append(session)
            self._session_closed = False
            self.release_confirmed = False

    def release(self, deadline=None) -> bool:
        from core.storage.operations.common import settlement_scope

        scope = settlement_scope(self.domain, deadline=deadline) if self.domain is not None else nullcontext()
        with scope:
            return self._release_handles(deadline=deadline)

    def _release_handles(self, deadline=None) -> bool:
        # Handle operations use their existing bounded transport contracts.
        # A failed close stays owned; the settlement carrier never runs the
        # business flow or submits the post-change child.
        complete = True
        for stage in ("session", "route", "auth"):
            try:
                if stage == "session" and not self._session_closed:
                    self.observe_session(self.session)
                    for session in self._sessions:
                        if id(session) in self._closed_sessions:
                            continue
                        try:
                            _close_protocol_session(session)
                            self._closed_sessions.add(id(session))
                        except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                            raise
                        except Exception:
                            complete = False
                            logger.warning("邮箱换绑协议会话关闭未确认", exc_info=True)
                    self._session_closed = len(self._closed_sessions) == len(self._sessions)
                elif stage == "route" and not self._route_released:
                    if self.route is not None:
                        from core.accounts.operation_results import AccountRouteCleanup
                        if not isinstance(self.route, AccountRouteCleanup):
                            self.route = AccountRouteCleanup(self.route, run_id=0, domain=self.domain)
                        if self.route.release(reason="email-change-completed", deadline=deadline) is False:
                            complete = False
                            continue
                    self._route_released = True
                elif stage == "auth" and not self._auth_closed:
                    if self.target_auth is not None and self.writeback_confirmed and not self._auth_result_set:
                        self.target_auth.set_result({"ok": True})
                        self._auth_result_set = True
                    if not self._auth_stack_unwound:
                        # ContextVar tokens belong to the business thread.
                        # ExitStack consumes its callbacks even when closing
                        # raises, so retry the retained actor itself later.
                        self._auth_stack_unwound = True
                        if self.auth_stack is not None:
                            self.auth_stack.close()
                    elif self.target_auth is not None:
                        self.target_auth.close()
                    if self.target_auth is not None:
                        thread = getattr(self.target_auth, "heartbeat_thread", None)
                        if thread is not None and thread.is_alive():
                            complete = False
                            continue
                        row = getattr(self.target_auth, "row", None)
                        if isinstance(row, Mapping) and row and row.get("state") not in {"confirmed", "cancelled"}:
                            # EmailAuthSession.close preserves an active row
                            # on transport failure. Its None return is not a
                            # physical close receipt.
                            complete = False
                            continue
                    self._auth_closed = True
            except task_gateway.OperationSettlementPending:
                complete = False
            except (task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                raise
            except Exception:
                complete = False
                logger.warning("邮箱换绑资源关闭未确认: resource=%s", stage, exc_info=True)
        self.release_confirmed = complete and self._session_closed and self._route_released and self._auth_closed
        return self.release_confirmed
