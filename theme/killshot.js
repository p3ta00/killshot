(() => {
  const root = document.documentElement;
  const toggle = document.querySelector('.mobile-nav-toggle');
  const input = document.querySelector('#nav-search');
  toggle?.addEventListener('click', () => {
    const open = root.classList.toggle('nav-open');
    toggle.setAttribute('aria-expanded', String(open));
  });
  input?.addEventListener('input', () => {
    const query = input.value.trim().toLowerCase();
    document.querySelectorAll('#primary-nav .nav-item').forEach((item) => {
      const ownLink = item.querySelector(':scope > a');
      if (!ownLink) return;
      item.classList.toggle('nav-filtered', !!query && !ownLink.textContent.toLowerCase().includes(query));
    });
    if (query) document.querySelectorAll('#primary-nav details').forEach((node) => { node.open = true; });
  });
})();
