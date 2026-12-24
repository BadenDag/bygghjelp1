(function () {
  const toggle = document.querySelector("[data-menu-toggle]");
  const mobileNav = document.querySelector("[data-mobile-nav]");
  const iconOpen = document.querySelector("[data-menu-icon-open]");
  const iconClose = document.querySelector("[data-menu-icon-close]");
  let mobileMenuOpen = false;

  if (toggle && mobileNav) {
    toggle.addEventListener("click", function () {
      mobileMenuOpen = mobileNav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(mobileMenuOpen));
      toggle.setAttribute("aria-label", mobileMenuOpen ? "Lukk meny" : "Åpne meny");
      if (iconOpen && iconClose) {
        iconOpen.toggleAttribute("hidden", mobileMenuOpen);
        iconClose.toggleAttribute("hidden", !mobileMenuOpen);
      }
    });
  }

  document.querySelectorAll("[data-scroll-top]").forEach(function (button) {
    button.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  // Netlify leverer sidene uten .html (/tjenester), lokalt heter de tjenester.html.
  // Sammenlign derfor sidenavnet uten endelse, ellers blir ingen menylenke markert.
  function pageName(path) {
    const last = path.split("#")[0].split("?")[0].replace(/\/+$/, "").split("/").pop() || "index";
    return last.replace(/\.html$/, "") || "index";
  }

  const currentPage = pageName(window.location.pathname);

  document.querySelectorAll("[data-nav-link]").forEach(function (link) {
    if (pageName(link.getAttribute("href") || "") === currentPage) {
      link.classList.add("is-active");
      link.setAttribute("aria-current", "page");
    }
  });

  // Kontaktskjema: sendes til Netlify Forms uten å forlate siden
  const contactForm = document.querySelector("[data-contact-form]");
  if (contactForm) {
    contactForm.addEventListener("submit", function (event) {
      event.preventDefault();
      const status = contactForm.querySelector("[data-form-status]");
      const button = contactForm.querySelector("button[type=submit]");
      button.disabled = true;
      fetch("/", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams(new FormData(contactForm)).toString(),
      })
        .then(function (response) {
          if (!response.ok) throw new Error(String(response.status));
          contactForm.reset();
          status.textContent = "Takk. Meldingen er sendt, og vi tar kontakt.";
        })
        .catch(function () {
          status.textContent = "Meldingen ble ikke sendt. Ring 909 74 860 eller skriv til post@bygghjelp1.no.";
        })
        .finally(function () {
          button.disabled = false;
          status.hidden = false;
        });
    });
  }
})();
