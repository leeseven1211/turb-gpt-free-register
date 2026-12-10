// 旧账号日志窗口沿用共享滚动锁；Vue 弹窗由各自组件管理。
(() => {
  let scrollY = 0;
  window.updateModalScrollLock = () => {
    const open = ['liveLogPanel','accountDetailDrawer','emailChangeModal'].some(id => {
      const panel = document.getElementById(id);
      return panel && !panel.closest('.hidden,[hidden]');
    });
    const locked = document.body.classList.contains('modal-open');
    if (open && !locked) {
      scrollY = window.scrollY || document.documentElement.scrollTop || 0;
      document.body.style.top = `-${scrollY}px`;
      document.body.classList.add('modal-open');
      document.documentElement.style.overflow = 'hidden';
    } else if (!open && locked) {
      document.body.classList.remove('modal-open');
      document.body.style.top = '';
      document.documentElement.style.overflow = '';
      window.scrollTo(0,scrollY);
    }
  };
  window.closeLiveLogModal = () => {
    liveLogEmail = null; clearInterval(liveLogTimer);
    document.getElementById('liveLogPanel')?.classList.add('hidden');
    window.updateModalScrollLock();
  };
  document.addEventListener('keydown',event => {
    if (event.key !== 'Escape' || document.querySelector('dialog[open]')) return;
    const live = document.getElementById('liveLogPanel');
    if (live && !live.closest('.hidden,[hidden]')) window.closeLiveLogModal();
  });
})();
