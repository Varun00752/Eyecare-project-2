/* ==========================================================================
   EyeCare AI — Lightweight GPU-Accelerated Motion Engine (GSAP + ScrollTrigger)
   ========================================================================== */
(function () {
  "use strict";

  const reducedMotion =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const hasGsap = typeof window.gsap !== "undefined";
  const hasScrollTrigger = typeof window.ScrollTrigger !== "undefined";

  if (hasGsap && hasScrollTrigger) {
    window.gsap.registerPlugin(window.ScrollTrigger);
  }

  function initScrollProgress() {
    const fill = document.querySelector(".site-scroll-progress__fill");
    if (!fill) return;

    let ticking = false;
    function update() {
      const max =
        document.documentElement.scrollHeight - window.innerHeight;
      const ratio = max > 0 ? window.scrollY / max : 0;
      fill.style.transform =
        "scaleX(" + Math.max(0, Math.min(1, ratio)) + ")";
      ticking = false;
    }

    window.addEventListener(
      "scroll",
      function () {
        if (!ticking) {
          ticking = true;
          window.requestAnimationFrame(update);
        }
      },
      { passive: true }
    );
    window.addEventListener("resize", update, { passive: true });
    update();
  }

  function initMagneticButtons() {
    if (
      reducedMotion ||
      !hasGsap ||
      !window.matchMedia("(pointer: fine)").matches
    ) {
      return;
    }
    const buttons = document.querySelectorAll(".btn-magnetic");
    buttons.forEach(function (btn) {
      const strength = parseFloat(btn.dataset.magneticStrength || "0.22");
      btn.addEventListener("mousemove", function (e) {
        const rect = btn.getBoundingClientRect();
        const relX = e.clientX - rect.left - rect.width / 2;
        const relY = e.clientY - rect.top - rect.height / 2;
        window.gsap.to(btn, {
          x: relX * strength,
          y: relY * strength,
          duration: 0.3,
          ease: "power2.out",
          overwrite: "auto",
        });
      });
      btn.addEventListener("mouseleave", function () {
        window.gsap.to(btn, {
          x: 0,
          y: 0,
          duration: 0.45,
          ease: "power3.out",
          overwrite: "auto",
        });
      });
    });
  }

  function initGlobalReveals() {
    const reveals = document.querySelectorAll(".ed-reveal");
    if (reducedMotion || !hasGsap || !hasScrollTrigger) {
      reveals.forEach(function (el) {
        el.style.opacity = "1";
        el.style.transform = "none";
      });
      return;
    }

    reveals.forEach(function (el) {
      const delay = parseFloat(el.dataset.delay || "0");
      window.gsap.fromTo(
        el,
        { y: 20, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.65,
          delay: delay,
          ease: "power2.out",
          scrollTrigger: {
            trigger: el,
            start: "top 88%",
            toggleActions: "play none none reverse",
          },
        }
      );
    });

    const clipFrames = document.querySelectorAll(".ed-clip-reveal");
    clipFrames.forEach(function (frame) {
      const innerImg = frame.querySelector("img");
      window.gsap.fromTo(
        frame,
        { y: 24, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.75,
          ease: "power2.out",
          scrollTrigger: {
            trigger: frame,
            start: "top 86%",
            toggleActions: "play none none reverse",
          },
        }
      );
      if (innerImg) {
        window.gsap.fromTo(
          innerImg,
          { scale: 1.08 },
          {
            scale: 1,
            ease: "none",
            scrollTrigger: {
              trigger: frame,
              start: "top 90%",
              end: "bottom 35%",
              scrub: true,
            },
          }
        );
      }
    });
  }

  function initNavbarScrollState() {
    const nav = document.querySelector(".ed-navbar");
    if (!nav) return;
    let ticking = false;
    function sync() {
      nav.classList.toggle("is-scrolled", window.scrollY > 18);
      ticking = false;
    }
    window.addEventListener(
      "scroll",
      function () {
        if (!ticking) {
          ticking = true;
          window.requestAnimationFrame(sync);
        }
      },
      { passive: true }
    );
    sync();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initScrollProgress();
    initNavbarScrollState();
    initMagneticButtons();
    initGlobalReveals();
  });

  window.EyeCareMotion = {
    reducedMotion: reducedMotion,
  };
})();
