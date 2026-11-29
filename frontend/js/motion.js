'use strict';

/**
 * PraanVayu Motion Engine
 * Lightweight, 60fps vanilla JS motion & bidirectional reverse scroll controller
 */

const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

let lastScrollY = 0;
let scrollDirection = 'down';
let ticking = false;

export function initMotion() {
  initScrollDirection();
  initScrollNav();
  initRevealObserver();
  initCountUp();
  initHeroParallax();
  initReverseMarquee();
  initFaqAccordion();
}

/**
 * 1. Scroll Direction & Velocity Tracking for Reverse Scroll Animations
 */
function initScrollDirection() {
  lastScrollY = window.scrollY;
  document.documentElement.setAttribute('data-scroll-dir', 'down');

  window.addEventListener('scroll', () => {
    if (!ticking) {
      requestAnimationFrame(() => {
        const currentY = window.scrollY;
        const delta = currentY - lastScrollY;

        if (Math.abs(delta) > 4) {
          const newDir = delta > 0 ? 'down' : 'up';
          if (newDir !== scrollDirection) {
            scrollDirection = newDir;
            document.documentElement.setAttribute('data-scroll-dir', scrollDirection);
          }
        }

        lastScrollY = currentY;
        ticking = false;
      });
      ticking = true;
    }
  }, { passive: true });
}

/**
 * 2. Sticky Floating Nav Scroll Effect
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
 * 3. Bidirectional IntersectionObserver for Forward & Reverse Scroll Reveals
 */
function initRevealObserver() {
  if (prefersReducedMotion) {
    document.querySelectorAll('.reveal, .reveal-stagger').forEach(el => el.classList.add('is-revealed'));
    return;
  }

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      const el = entry.target;
      const rect = entry.boundingClientRect;
      const windowHeight = window.innerHeight;

      if (entry.isIntersecting) {
        // Enters viewport: animate in
        el.classList.add('is-revealed');
      } else {
        // Exits viewport: reset when completely out of view so it re-animates on reverse scroll
        if (rect.top > windowHeight || rect.bottom < 0) {
          el.classList.remove('is-revealed');
        }
      }
    });
  }, {
    threshold: 0.08,
    rootMargin: '20px 0px 20px 0px'
  });

  document.querySelectorAll('.reveal, .reveal-stagger').forEach(el => observer.observe(el));
}

/**
 * 4. Count-up Numbers on Viewport Entry (With Reverse Scroll Support)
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

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      const el = entry.target;
      if (entry.isIntersecting) {
        const targetNum = parseInt(el.getAttribute('data-count'), 10);
        if (!isNaN(targetNum)) {
          animateCount(el, 0, targetNum, 1400);
        }
      } else {
        // Reset when scrolled out of view so reverse scroll re-triggers count up
        el.textContent = "0";
      }
    });
  }, { threshold: 0.15 });

  countElements.forEach(el => observer.observe(el));
}

export function animateCount(el, start, end, duration = 1400) {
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
 * 5. Hero Dusk Parallax & Reverse Content Fade
 */
function initHeroParallax() {
  if (prefersReducedMotion) return;

  const heroImage = document.querySelector('.hero-parallax-img');
  const heroContent = document.querySelector('.hero-content');
  if (!heroImage && !heroContent) return;

  let parallaxTicking = false;
  window.addEventListener('scroll', () => {
    if (!parallaxTicking) {
      requestAnimationFrame(() => {
        const scrollY = window.scrollY;
        if (scrollY < 900) {
          // Background translates down smoothly
          if (heroImage) {
            heroImage.style.transform = `translate3d(0, ${scrollY * 0.24}px, 0)`;
          }
          // Content lifts and gently fades when scrolling down, reverses back on scroll up
          if (heroContent) {
            const opacity = Math.max(0, 1 - scrollY / 540);
            const translateY = -scrollY * 0.14;
            heroContent.style.transform = `translate3d(0, ${translateY}px, 0)`;
            heroContent.style.opacity = `${opacity}`;
          }
        }
        parallaxTicking = false;
      });
      parallaxTicking = true;
    }
  }, { passive: true });
}

/**
 * 6. Reverse Scroll Response on Marquee Tracks
 */
function initReverseMarquee() {
  if (prefersReducedMotion) return;

  const tracks = document.querySelectorAll('.marquee-track');
  if (!tracks.length) return;

  let lastY = window.scrollY;
  window.addEventListener('scroll', () => {
    const currentY = window.scrollY;
    const delta = currentY - lastY;
    lastY = currentY;

    // React to scroll direction: subtle nudge on scroll
    tracks.forEach((track, idx) => {
      const isReverse = track.classList.contains('reverse');
      const factor = isReverse ? -1 : 1;
      const offset = (delta * 0.4) * factor;
      track.style.animationPlayState = 'running';
    });
  }, { passive: true });
}

/**
 * 7. FAQ Accordion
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
