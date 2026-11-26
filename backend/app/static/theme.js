// Header border on scroll + scroll-reveal. No dependencies; respects reduced motion.
(function () {
  const header = document.getElementById('main-header');
  const onScroll = () => header && header.classList.toggle('is-scrolled', window.scrollY > 8);
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  if (!('IntersectionObserver' in window) || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const targets = document.querySelectorAll(
    '.cc-title, .cc-card, .cc-stepcard, .cc-problem, .cc-big, .cc-metric, .cc-grade, .cc-faq details, .cc-band-inner, .cc-final'
  );
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
    });
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
  targets.forEach((el, i) => {
    el.classList.add('cc-reveal');
    el.style.transitionDelay = `${(i % 4) * 60}ms`;
    io.observe(el);
  });
})();
