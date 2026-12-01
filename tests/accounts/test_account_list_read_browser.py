"""Exercise the current accounts Vue bundle and shell against synthetic HTTP data."""
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from jinja2 import Environment, FileSystemLoader


WEBUI = Path(__file__).resolve().parents[2] / 'webui'


def _open_account_row_menu(page, row):
    more = row.get_by_role('button', name='更多账号操作')
    # 先让浏览器滚动到操作列，再用键盘打开菜单。
    more.focus()
    page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
    more.press('Enter')


def _exercise_current_page(width, *, team_promotions=False, check_dialog=False, check_toolbar=False):
    playwright = pytest.importorskip('playwright.sync_api')
    template = Environment(loader=FileSystemLoader(WEBUI / 'templates')).get_template('index.html')
    html = template.render(url_for=lambda _, filename, **kwargs: f'/static/{filename}')
    assert (WEBUI / 'static/task-center/accounts.js').is_file(), '缺少当前账号 Vue 构建产物'
    reason = '合成诊断 <状态已变更>，请核对原始记录。'
    defaults = {
        'has_access_token': False, 'has_account_password': False, 'totp_enabled': False,
        'email_invalid': False, 'email_invalid_reason': None, 'email_invalid_at': None,
        'email_invalid_source': None, 'plus_promo_kind': '', 'plus_promo_eligible': False,
        'plus_trial_eligible': False, 'plus_discount_eligible': False,
        'account_promotions': None, 'promotion_query_snapshot': None,
        'plan_check_country_results': [],
    }
    rows = [dict(defaults, **row) for row in [
        {'id': 7, 'email': 'first@example.test', 'current_plan_type': 'A&B',
         'has_account_password': True,
         'live_check_status': 'failed', 'live_check_http_status': 401, 'live_check_error': reason,
         'codex_status': 'failed', 'codex_error': reason,
         'extract_link_status': 'running', 'extract_link_message': '等待上游回复，稍后会再次读取任务记录'},
        {'id': 8, 'email': 'second@example.test', 'account_status_reason': '历史停用记录',
         'live_check_status': 'live', 'live_checked_at': '2026-11-15T10:20:00'},
        {'id': 9, 'email': 'third@example.test', 'codex_credential_state': 'pending_confirmation'},
    ]]
    promotions = [
        {'plan': 'go', 'kind': 'none'},
        {'plan': 'plus', 'kind': 'discount', 'discount_percentage': 50,
         'duration_num_periods': 2, 'duration_period': 'month'},
        {'plan': 'team', 'kind': 'free_trial', 'eligible': True,
         'campaign_id': 'team-1-month-free', 'title': 'Try Business free for 1 month',
         'duration_num_periods': 1, 'duration_period': 'month'},
    ]
    if team_promotions:
        rows[0].update(account_promotions=promotions, plan_check_status='success')
    reads, unexpected, assets = [], [], []

    def respond(route):
        request = route.request
        target = urlsplit(request.url)
        if target.hostname != 'accounts.test' or request.method != 'GET':
            unexpected.append((request.method, target.hostname, target.path))
            return route.abort()
        if target.path == '/':
            return route.fulfill(content_type='text/html', body=html)
        if target.path.startswith('/static/'):
            asset = (WEBUI / target.path.lstrip('/')).resolve()
            if not asset.is_relative_to((WEBUI / 'static').resolve()) or not asset.is_file():
                unexpected.append(('missing-static', target.path))
                return route.abort()
            assets.append(target.path)
            return route.fulfill(path=asset)
        query = parse_qs(target.query)
        if target.path.startswith('/api/accounts'):
            reads.append((target.path, query))
        if target.path in ('/api/accounts', '/api/accounts/plan-check-status'):
            number = int(query.get('page', ['1'])[0])
            size = int(query['page_size'][0])
            page_rows = rows if number == 1 else [dict(defaults, id=17, email='page-two@example.test')]
            payload = {
                'ok': True, 'items': page_rows, 'total': 21, 'page': number, 'page_size': size,
                'offset': (number - 1) * size, 'limit': size, 'revision': 'synthetic-current',
            }
            if target.path.endswith('/plan-check-status'):
                compact_fields = {'plan', 'kind', 'country', 'stale', 'discount_percentage',
                                  'duration_num_periods', 'duration_period'}
                payload.update(items=[dict(row, plan_details_revision='synthetic-details',
                                           plan_summary={'promotions': [
                                               {key: value for key, value in offer.items() if key in compact_fields}
                                               for offer in row['account_promotions']
                                           ] if isinstance(row['account_promotions'], list) else None,
                                                         'countries': []}) for row in page_rows],
                               status_fields=[], queue={'workers': 1, 'registration_workers': 1,
                                                        'queue_limit': 100, 'min_interval': 0, 'jitter': 0})
            else:
                payload.update(compact=True, facets={}, search_terms=[])
            return route.fulfill(json=payload)
        if target.path == '/api/accounts/7/roxy-profile':
            return route.fulfill(json={'ok': True, 'profile_id': None, 'window_name': None})
        if target.path == '/api/accounts/7/plan-details':
            return route.fulfill(json={'ok': True, 'item': {
                'account_promotions': promotions if team_promotions else None,
                'promotion_query_snapshot': None, 'plan_check_country_results': [],
            }})
        if target.path == '/api/accounts/7/secret' and query == {'field': ['account_password']}:
            return route.fulfill(json={'ok': True, 'value': 'password-from-secret-api'})
        if target.path.startswith('/api/accounts'):
            unexpected.append(('unhandled-accounts', target.path, query))
            return route.abort()
        # The real shared shell starts its overview and settings reads locally.
        return route.fulfill(json={'ok': True, 'features': {}, 'accounts': 0, 'email_sources': {}})

    with playwright.sync_playwright() as runtime:
        if not Path(runtime.chromium.executable_path).exists():
            pytest.skip('本机未安装隔离 Chromium 测试运行时')
        browser = runtime.chromium.launch()
        try:
            page = browser.new_page(viewport={'width': width, 'height': 840}, has_touch=width < 600,
                                    timezone_id='Asia/Shanghai')
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.set_default_timeout(5000)
            page.add_init_script("""
                window.syntheticCopies = [];
                Object.defineProperty(navigator, 'clipboard', {configurable: true,
                    value: {writeText: async text => window.syntheticCopies.push(text)}});
            """)
            page.route('**/*', respond)
            page.goto('https://accounts.test/')
            assert not reads, '隐藏账号页不能提前读取账号列表'
            page.evaluate("activateTab('accounts', false, 'none')")
            items = page.locator('#accounts-list-root tr[data-account-row]')
            playwright.expect(items).to_have_count(3)
            assert '/static/task-center/accounts.js' in assets
            if check_toolbar:
                button = page.get_by_role('button', name='筛选邮箱状态', exact=True)
                label = button.locator('.tc-column-filter-label')
                assert label.evaluate("""el => {
                    const range = document.createRange();
                    range.selectNodeContents(el);
                    return range.getClientRects().length;
                }""") == 1, '邮箱状态四个字应在同一行'
                search_box = page.locator('#accountAdvancedSearchV2').bounding_box()
                button_box = button.bounding_box()
                assert search_box['x'] + search_box['width'] <= button_box['x']
                assert search_box['y'] < button_box['y'] + button_box['height'] / 2 < search_box['y'] + search_box['height']
                assert button_box['x'] + button_box['width'] <= width
                button.click()
                playwright.expect(page.get_by_role('dialog', name='筛选邮箱状态')).to_be_visible()
                return
            if check_dialog:
                _check_floating_detail(page, items, playwright.expect, width)
                assert not unexpected, unexpected
                assert not errors, errors
                return
            batch_summary = page.locator('#accountsMoreActionsV2 summary')
            batch_menu = page.locator('#accountsMoreActionsV2 .toolbar-overflow-menu')
            batch_summary.click()
            playwright.expect(batch_menu).to_be_visible()
            playwright.expect(batch_menu.get_by_role('button', name='归档选中', exact=True)).to_be_visible()
            assert batch_menu.evaluate("""menu => {
                const panel = menu.getBoundingClientRect();
                const table = document.querySelector('.ac-table-scroll').getBoundingClientRect();
                const overlapTop = Math.max(panel.top, table.top);
                return overlapTop + 4 < Math.min(panel.bottom, table.bottom)
                    && menu.contains(document.elementFromPoint(panel.left + 16, overlapTop + 4));
            }"""), '表格滚动区与批量菜单重叠时，菜单应当可点击'
            page.keyboard.press('Escape')
            playwright.expect(batch_menu).to_be_hidden()
            playwright.expect(batch_summary).to_be_focused()
            pagination = page.get_by_role('navigation', name='账号列表分页')
            playwright.expect(pagination.get_by_label('每页条数')).to_have_value('20')
            assert next(query['page_size'] for path, query in reads if path == '/api/accounts') == ['20']
            first = items.first
            if width >= 600:
                if team_promotions:
                    playwright.expect(first.locator('.account-promotion-label')).to_have_text(['Team', 'Plus', 'Go'])
                    for plan, tone, color in [('team', 'is-free', 'rgb(24, 119, 107)'),
                                              ('plus', 'is-discount', 'rgb(37, 99, 235)'),
                                              ('go', 'is-muted', 'rgb(100, 116, 139)')]:
                        tag = first.locator(f'[data-promotion-plan="{plan}"]')
                        playwright.expect(tag).to_have_class(f'account-promotion-tag {tone}')
                        assert tag.evaluate('node => getComputedStyle(node).color') == color
                    team = first.locator('[data-promotion-plan="team"]')
                    team.scroll_into_view_if_needed()
                    page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
                    team.hover()
                    tooltip = page.locator('#accountsHoverTooltip')
                    playwright.expect(tooltip).to_be_visible()
                    playwright.expect(tooltip).to_contain_text('Team（Business）: 免费试用 1个月')
                    page.keyboard.press('Escape')
                assert first.locator('.col-account-status').inner_text().splitlines() == ['Token 异常', 'HTTP 401']
                assert first.locator('.col-status').inner_text().splitlines() == ['失败', '执行异常']
                assert first.locator('.col-status .account-cell-line--sub').get_attribute('title') == reason
                assert first.locator('.col-plan .account-cell-line--sub').inner_text() == '提链中'
                assert items.nth(1).locator('.col-account-status').inner_text().splitlines() == ['查活通过', '11-15 10:20']
                assert items.nth(2).locator('.col-status').inner_text() == '凭据核验缺失'
                first.get_by_role('button', name='详情', exact=True).click()
            else:
                playwright.expect(first.locator('.acc-mobile-dot.is-bad')).to_be_visible()
                playwright.expect(items.nth(1).locator('.acc-mobile-dot.is-ok')).to_be_visible()
                playwright.expect(items.nth(2).locator('.acc-mobile-dot.is-warn')).to_be_visible()
                assert first.locator('.acc-mobile-meta').inner_text() == 'A&B · 2FA 未验证 · Codex 失败'
                first.locator('[data-account-detail-id="7"]').first.tap()
            drawer = page.get_by_role('dialog', name='first@example.test', exact=True)
            playwright.expect(drawer).to_be_visible()
            assert reason in drawer.inner_text()
            assert rows[0]['extract_link_message'] in drawer.inner_text()
            assert 'A&B' in drawer.inner_text()
            if team_promotions:
                playwright.expect(drawer).to_contain_text('Team（Business）: 免费试用 1个月')
                playwright.expect(drawer).to_contain_text('活动 team-1-month-free')
                assert not unexpected, unexpected
                assert not errors, errors
                return
            assert drawer.locator('script,img').count() == 0
            drawer.get_by_role('button', name='关闭账号详情').click()
            playwright.expect(drawer).not_to_be_visible()
            _open_account_row_menu(page, first)
            menu = page.locator('[data-account-menu="7"]')
            menu.get_by_role('button', name='复制账号密码', exact=True).click()
            page.wait_for_function("window.syntheticCopies.length === 1")
            assert page.evaluate('window.syntheticCopies') == ['password-from-secret-api']
            assert ('/api/accounts/7/secret', {'field': ['account_password']}) in reads
            pagination.get_by_role('button', name='下一页').click()
            playwright.expect(items).to_have_count(1)
            playwright.expect(items.first).to_contain_text('page-two@example.test')
            playwright.expect(pagination).to_contain_text('共 21 条')
            list_reads = [query for path, query in reads if path == '/api/accounts']
            assert list_reads[-1]['page'] == ['2']
            assert list_reads[-1]['page_size'] == ['20']
            assert list_reads[-1]['include_facets'] == ['0']
            with page.expect_response(lambda response: urlsplit(response.url).path == '/api/accounts') as refreshed:
                page.locator('#btnRefreshAccountsV2').click()
            refreshed_query = parse_qs(urlsplit(refreshed.value.url).query)
            assert refreshed_query['page'] == ['2']
            assert refreshed_query['page_size'] == ['20']
            assert 'include_facets' not in refreshed_query
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), '页面不应横向溢出'
            assert not unexpected, unexpected
            assert not errors, errors
        finally:
            browser.close()


def _check_floating_detail(page, items, expect, width):
    second_copy = items.nth(1).get_by_role('button', name='复制邮箱')
    second_copy.click()
    page.wait_for_function("window.syntheticCopies.length === 1")
    assert page.evaluate('window.syntheticCopies') == ['second@example.test']
    expect(page.get_by_role('dialog')).not_to_be_visible()

    trigger = items.first.get_by_role('button', name='first@example.test', exact=True)
    if width < 600:
        trigger.tap()
    else:
        trigger.click()
    dialog = page.get_by_role('dialog', name='first@example.test', exact=True)
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role('button', name='关闭账号详情')).to_be_focused()
    bounds = dialog.bounding_box()
    # 页面会为系统滚动条预留空间，浮窗应在可用的遮罩区域居中。
    backdrop = page.locator('#accountDetailBackdrop').bounding_box()
    left, top = bounds['x'] - backdrop['x'], bounds['y'] - backdrop['y']
    margins = (left, backdrop['width'] - left - bounds['width'],
               top, backdrop['height'] - top - bounds['height'])
    assert min(margins) > 0, '浮窗四周应有留白'
    assert abs(margins[0] - margins[1]) <= 2 and abs(margins[2] - margins[3]) <= 2, '浮窗应在视口居中'

    body = dialog.locator('#accountDetailBody')
    heading = dialog.get_by_role('heading', name='first@example.test', exact=True)
    heading_top = heading.bounding_box()['y']
    assert body.evaluate("""el => {
        if (!['auto', 'scroll'].includes(getComputedStyle(el).overflowY)) return false;
        el.scrollTop = el.scrollHeight;
        return el.scrollTop > 0;
    }"""), '长详情应能在正文区域内滚动'
    assert heading.bounding_box()['y'] == pytest.approx(heading_top), '滚动正文时标题应保持可见'

    detail_copy = dialog.get_by_role('button', name='复制邮箱')
    detail_copy.click()
    page.wait_for_function("window.syntheticCopies.length === 2")
    assert page.evaluate('window.syntheticCopies') == ['second@example.test', 'first@example.test']
    expect(dialog).to_be_visible()
    if width >= 600:
        for key in ('Tab', 'Tab', 'Tab', 'Shift+Tab', 'Shift+Tab', 'Shift+Tab'):
            page.keyboard.press(key)
            assert dialog.evaluate('el => el.contains(document.activeElement)'), 'Tab 焦点应留在浮窗内'

    page.keyboard.press('Escape')
    expect(dialog).not_to_be_visible()
    expect(trigger).to_be_focused()


@pytest.mark.parametrize('width', [1440, 375])
def test_floating_account_detail_and_email_copy(width):
    _exercise_current_page(width, check_dialog=True)


@pytest.mark.parametrize('width', [1440, 1124, 375, 320])
def test_email_status_button_label_stays_on_one_line(width):
    _exercise_current_page(width, check_toolbar=True)


@pytest.mark.parametrize('width', [1440, 375])
def test_current_page_shows_compact_status_and_complete_detail(width):
    _exercise_current_page(width)


@pytest.mark.parametrize('width', [1440, 375])
def test_current_page_shows_team_promotion(width):
    _exercise_current_page(width, team_promotions=True)


def test_archived_accounts_only_appear_in_archive_view():
    playwright = pytest.importorskip('playwright.sync_api')
    template = Environment(loader=FileSystemLoader(WEBUI / 'templates')).get_template('index.html')
    html = template.render(url_for=lambda _, filename, **kwargs: f'/static/{filename}')
    team = {'team_id': '42', 'workspace_id': 'synthetic', 'name': '合成工作区',
            'display_name': None, 'role': 'member', 'membership_state': 'joined', 'last_verified_at': None}
    rows = {
        row['id']: {'email': f"account-{row['id']}@example.test", 'archived': False,
                    'current_plan_type': 'free', 'team_memberships': [], **row}
        for row in [
            {'id': 7},
            {'id': 8, 'current_plan_type': 'plus', 'account_status': 'deactivated', 'team_memberships': [team]},
            {'id': 9, 'team_memberships': [team]},
            {'id': 10, 'current_plan_type': 'plus', 'archived': True},
            {'id': 11, 'team_memberships': [team], 'archived': True},
            {'id': 12, 'archived': True},
        ]
    }
    writes, unexpected = [], []

    def respond(route):
        request = route.request
        target = urlsplit(request.url)
        if target.hostname != 'accounts.test':
            unexpected.append(target.hostname)
            return route.abort()
        if request.method == 'POST' and target.path == '/api/accounts/8/archive':
            archived = request.post_data_json['archived']
            writes.append(archived)
            rows[8]['archived'] = archived
            return route.fulfill(json={'ok': True, 'updated': True, 'id': 8, 'archived': archived})
        if request.method != 'GET':
            unexpected.append((request.method, target.path))
            return route.abort()
        if target.path == '/':
            return route.fulfill(content_type='text/html', body=html)
        if target.path.startswith('/static/'):
            asset = (WEBUI / target.path.lstrip('/')).resolve()
            if not asset.is_relative_to((WEBUI / 'static').resolve()) or not asset.is_file():
                unexpected.append(('missing-static', target.path))
                return route.abort()
            return route.fulfill(path=asset)
        if target.path in ('/api/accounts', '/api/accounts/plan-check-status'):
            query = parse_qs(target.query)
            archived = query.get('archived', ['0'])[0]
            plus = query.get('plus_scope', ['all'])[0]
            team_scope = query.get('team_scope', ['all'])[0]
            result = [
                row for row in reversed(rows.values())
                if (archived == 'all' or row['archived'] == (archived == 'only'))
                and (plus == 'all' or (row['current_plan_type'] == 'plus') == (plus == 'plus'))
                and (team_scope == 'all' or bool(row['team_memberships']) == (team_scope == 'team'))
            ]
            page_size = int(query['page_size'][0])
            payload = {'ok': True, 'items': result, 'total': len(result), 'page': 1,
                       'page_size': page_size, 'offset': 0, 'limit': page_size, 'revision': 'synthetic-current'}
            if target.path.endswith('/plan-check-status'):
                payload.update(items=[dict(row, plan_details_revision='synthetic-details',
                                           plan_summary={'promotions': None, 'countries': []}) for row in result],
                               status_fields=[], queue={})
            else:
                payload.update(compact=True, facets={}, search_terms=[])
            return route.fulfill(json=payload)
        if target.path.startswith('/api/accounts'):
            unexpected.append(('unhandled-accounts', target.path))
            return route.abort()
        return route.fulfill(json={'ok': True, 'features': {}, 'accounts': 0, 'email_sources': {}})

    with playwright.sync_playwright() as runtime:
        if not Path(runtime.chromium.executable_path).exists():
            pytest.skip('本机未安装隔离 Chromium 测试运行时')
        browser = runtime.chromium.launch()
        try:
            page = browser.new_page(viewport={'width': 1440, 'height': 840}, timezone_id='Asia/Shanghai')
            page.set_default_timeout(5000)
            errors, confirmations = [], []

            def accept_confirmation(dialog):
                confirmations.append(dialog.message)
                dialog.accept()

            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('dialog', accept_confirmation)
            page.route('**/*', respond)
            page.goto('https://accounts.test/')
            page.locator('button[data-tab="accounts"]').click()
            nav = page.locator('[data-module-subnav="accounts"]')
            emails = page.locator('#accounts-list-root tr[data-account-row] .acc-v2-email')
            pagination = page.get_by_role('navigation', name='账号列表分页')

            def expect_accounts(*ids):
                playwright.expect(emails).to_have_text([rows[account_id]['email'] for account_id in ids])
                playwright.expect(pagination).to_contain_text(f'共 {len(ids)} 条')

            def set_archive_state(action):
                row = page.locator('[data-account-row="8"]')
                _open_account_row_menu(page, row)
                page.locator('[data-account-menu="8"]').get_by_role('button', name=action, exact=True).click()

            expect_accounts(7)
            nav.get_by_role('button', name='Team 账号').click()
            expect_accounts(9, 8)
            nav.get_by_role('button', name='归档账号').click()
            expect_accounts(12, 11, 10)
            nav.get_by_role('button', name='Plus 账号').click()
            expect_accounts(8)
            set_archive_state('归档')
            playwright.expect(page.get_by_text('暂无匹配账号', exact=True)).to_be_visible()
            nav.get_by_role('button', name='Team 账号').click()
            expect_accounts(9)
            nav.get_by_role('button', name='归档账号').click()
            expect_accounts(12, 11, 10, 8)
            set_archive_state('恢复')
            expect_accounts(12, 11, 10)
            nav.get_by_role('button', name='Plus 账号').click()
            expect_accounts(8)
            nav.get_by_role('button', name='Team 账号').click()
            expect_accounts(9, 8)
            assert writes == [True, False]
            assert '归档后可在「归档账号」查看' in confirmations[0]
            assert '恢复后会按当前套餐和 Team 归属显示' in confirmations[1]
            assert not unexpected, unexpected
            assert not errors, errors
        finally:
            browser.close()
