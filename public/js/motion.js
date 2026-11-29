/**
 * PraanVayu Motion Engine
 * Lightweight, 60fps vanilla JS motion & reveal controller
 */

const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export function initMotion() {
  initScrollNav();
  initRevealObserver();
  initCountUp();
  initHeroParallax();
  initFaqAccordion();
}

/**
 * 1. Sticky Floating Nav Scroll Effect
 */
function initScrollNav() {
  const nav = document.querySelector('.nav-sticky');
  if (!nav) return;

  const onScroll = () => {
    if (window.scrollY > 40) {
      nav.classList.add('nav-scrolled');
    } else {
      nav.classList.remove('nav-scrolled');
    }
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
}

/**
 * 2. IntersectionObserver for Reveal Animations
 */
function initRevealObserver() {
  if (prefersReducedMotion) {
    document.querySelectorAll('.reveal, .reveal-stagger').forEach(el => el.classList.add('is-revealed'));
    return;
  }

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-revealed');
        obs.unobserve(entry.target);
      }
    });
  }, {
    threshold: 0.12,
    rootMargin: '0px 0px -40px 0px'
  });

  document.querySelectorAll('.reveal, .reveal-stagger').forEach(el => observer.observe(el));
}

/**
 * 3. Count-up Numbers on Viewport Entry
 */
function initCountUp() {
  const countElements = document.querySelectorAll('[data-count]');
  if (!countElements.length) return;

  if (prefersReducedMotion) {
    countElements.forEach(el => {
      el.textContent = el.getAttribute('data-count');
    });
    return;
  }

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const el = entry.target;
        const targetNum = parseInt(el.getAttribute('data-count'), 10);
        if (!isNaN(targetNum)) {
          animateCount(el, 0, targetNum, 1600);
        }
        obs.unobserve(el);
      }
    });
  }, { threshold: 0.2 });

  countElements.forEach(el => observer.observe(el));
}

export function animateCount(el, start, end, duration = 1500) {
  if (prefersReducedMotion) {
    el.textContent = end;
    return;
  }

  const startTime = performance.now();
  const step = (currentTime) => {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);
    // Ease-out cubic: 1 - pow(1 - x, 3)
    const easeProgress = 1 - Math.pow(1 - progress, 3);
    const current = Math.floor(start + (end - start) * easeProgress);
    el.textContent = current;

    if (progress < 1) {
      requestAnimationFrame(step);
    } else {
      el.textContent = end;
    }
  };
  requestAnimationFrame(step);
}

/**
 * 4. Hero Dusk Parallax
 */
function initHeroParallax() {
  if (prefersReducedMotion) return;

  const heroImage = document.querySelector('.hero-parallax-img');
  if (!heroImage) return;

  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) {
      requestAnimationFrame(() => {
        const scrollY = window.scrollY;
        if (scrollY < 900) {
          heroImage.style.transform = `translate3d(0, ${scrollY * 0.22}px, 0)`;
        }
        ticking = false;
      });
      ticking = true;
    }
  }, { passive: true });
}

/**
 * 5. FAQ Accordion
 */
function initFaqAccordion() {
  const faqItems = document.querySelectorAll('.faq-item');
  faqItems.forEach(item => {
    const trigger = item.querySelector('.faq-trigger');
    const content = item.querySelector('.faq-content');
    if (!trigger || !content) return;

    trigger.addEventListener('click', () => {
      const isExpanded = trigger.getAttribute('aria-expanded') === 'true';
      
      // Close other open accordions in group
      faqItems.forEach(other => {
        if (other !== item) {
          other.classList.remove('is-open');
          const otherTrigger = other.querySelector('.faq-trigger');
          if (otherTrigger) otherTrigger.setAttribute('aria-expanded', 'false');
        }
      });

      // Toggle current
      if (isExpanded) {
        item.classList.remove('is-open');
        trigger.setAttribute('aria-expanded', 'false');
      } else {
        item.classList.add('is-open');
        trigger.setAttribute('aria-expanded', 'true');
      }
    });
  });
}

document.addEventListener('DOMContentLoaded', initMotion);
