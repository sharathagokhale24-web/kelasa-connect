document.addEventListener("DOMContentLoaded", () => {
  // 1. Show / Hide Password toggle buttons
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      btn.setAttribute("aria-label", showing ? "Show password" : "Hide password");
      btn.textContent = showing ? "👁" : "🙈";
    });
  });

  // 2. Highlight tappable choice pills (radio groups)
  document.querySelectorAll(".choice-pill input[type='radio']").forEach((radio) => {
    const syncGroup = () => {
      document
        .querySelectorAll(`.choice-pill input[name='${radio.name}']`)
        .forEach((el) => {
          el.closest(".choice-pill")?.classList.toggle("selected", el.checked);
        });
    };
    radio.addEventListener("change", syncGroup);
    syncGroup();
  });

  // 3. Skill icon tiles + matching experience stepper visibility
  document.querySelectorAll(".skill-tile input[type='checkbox']").forEach((checkbox) => {
    const syncTile = () => {
      checkbox.closest(".skill-tile")?.classList.toggle("selected", checkbox.checked);
      const expRow = document.querySelector(`[data-exp-row='${checkbox.value}']`);
      if (expRow) expRow.classList.toggle("hidden", !checkbox.checked);
    };
    checkbox.addEventListener("change", syncTile);
    syncTile();
  });

  // 4. + / − Stepper buttons for years of experience
  document.querySelectorAll("[data-stepper]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-target");
      const delta = parseInt(btn.getAttribute("data-stepper"), 10);
      const input = document.getElementById(targetId);
      if (!input) return;
      const min = parseInt(input.min || "0", 10);
      const max = parseInt(input.max || "50", 10);
      const current = parseInt(input.value || "0", 10);
      input.value = String(Math.min(max, Math.max(min, current + delta)));
    });
  });

  // 4b. Toggle custom "Other" locality fields on registration forms
  document.querySelectorAll("[data-location-select]").forEach((sel) => {
    const targetId = sel.getAttribute("data-location-select");
    const box = document.getElementById(targetId);
    if (!box) return;
    const syncCustomLoc = () => {
      box.style.display = sel.value === "other" ? "grid" : "none";
    };
    sel.addEventListener("change", syncCustomLoc);
    syncCustomLoc();
  });

  // 5. Multi-step registration wizard navigation with clear inline validation
  document.querySelectorAll("[data-wizard]").forEach((form) => {
    const steps = Array.from(form.querySelectorAll(".reg-step"));
    const dots = Array.from(form.querySelectorAll(".step-dot"));
    const stepLabel = form.querySelector("[data-step-label]");
    let current = 0;

    const showStep = (index) => {
      current = Math.max(0, Math.min(steps.length - 1, index));
      steps.forEach((step, i) => step.classList.toggle("active", i === current));
      dots.forEach((dot, i) => {
        dot.classList.toggle("active", i === current);
        dot.classList.toggle("done", i < current);
      });
      if (stepLabel) {
        stepLabel.textContent = `Step ${current + 1} of ${steps.length}`;
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    };

    const normalizePhone = (raw) => {
      let digits = (raw || "").replace(/\D/g, "");
      if (digits.length === 12 && digits.startsWith("91")) digits = digits.slice(2);
      if (digits.length === 11 && digits.startsWith("0")) digits = digits.slice(1);
      return digits;
    };

    const validateStep = (stepEl) => {
      const inputs = stepEl.querySelectorAll("input, select");
      for (const el of inputs) {
        if (!el.hasAttribute("data-step-required")) continue;
        const val = (el.value || "").trim();
        if (!val) {
          el.focus();
          showToast("Please fill this required field first.");
          return false;
        }
        if (el.name === "phone" && !/^[6-9]\d{9}$/.test(normalizePhone(val))) {
          el.focus();
          showToast("Enter a valid 10-digit mobile number starting with 6, 7, 8, or 9.");
          return false;
        }
        if (el.name === "password" && val.length < 8) {
          el.focus();
          showToast("Password must be at least 8 characters long.");
          return false;
        }
        if ((el.name === "full_name" || el.name === "contact_name") && val.length < 2) {
          el.focus();
          showToast("Please enter at least 2 characters for your name.");
          return false;
        }
        if (el.name === "location_id" && val === "other") {
          const customArea = stepEl.querySelector("input[name='custom_area']");
          if (customArea && customArea.value.trim().length < 2) {
            customArea.focus();
            showToast("Please type your locality / village name.");
            return false;
          }
        }
      }
      return true;
    };

    form.querySelectorAll("[data-next-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!validateStep(steps[current])) return;
        showStep(current + 1);
      });
    });

    form.querySelectorAll("[data-prev-step]").forEach((btn) => {
      btn.addEventListener("click", () => showStep(current - 1));
    });

    // Final submit check: ensure at least 1 skill (on worker form) and consent box
    form.addEventListener("submit", (e) => {
      const skillBoxes = form.querySelectorAll("input[name='skill_ids']");
      if (skillBoxes.length > 0 && !Array.from(skillBoxes).some((cb) => cb.checked)) {
        e.preventDefault();
        showToast("Please tap at least one skill you know.");
        return;
      }
      const consent = form.querySelector("input[name='consent']");
      if (consent && !consent.checked) {
        e.preventDefault();
        consent.focus();
        showToast("Please tick the consent checkbox to finish registering.");
      }
    });

    // If server returned validation errors, jump directly to the step holding the first error
    const firstErr = form.querySelector(".form-error");
    if (firstErr) {
      const errStep = firstErr.closest(".reg-step");
      const errIndex = steps.indexOf(errStep);
      showStep(errIndex >= 0 ? errIndex : 0);
    } else {
      showStep(0);
    }
  });

  // 6. Instant JS fetch() availability toggle on Worker Dashboard
  const availBtn = document.getElementById("availability-toggle");
  if (availBtn) {
    availBtn.addEventListener("click", async () => {
      const csrfMeta = document.querySelector("meta[name='csrf-token']");
      const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";
      const nextStatus = availBtn.dataset.status === "available" ? "busy" : "available";
      availBtn.disabled = true;
      try {
        const resp = await fetch("/worker/availability", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
          },
          body: JSON.stringify({ status: nextStatus }),
        });
        const data = await resp.json();
        if (data.ok) {
          availBtn.dataset.status = data.status;
          const isAvail = data.status === "available";
          availBtn.classList.toggle("is-available", isAvail);
          availBtn.classList.toggle("is-busy", !isAvail);
          const label = availBtn.querySelector("[data-avail-label]");
          if (label) {
            label.textContent = isAvail ? availBtn.dataset.labelAvailable : availBtn.dataset.labelBusy;
          }
          showToast(data.message);
        } else {
          showToast("Could not update status. Please try again.");
        }
      } catch (err) {
        showToast("Network issue. Please try again.");
      } finally {
        availBtn.disabled = false;
      }
    });
  }

  // 7. Confirmation prompts for destructive actions
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    el.addEventListener("click", (e) => {
      if (!window.confirm(el.getAttribute("data-confirm"))) {
        e.preventDefault();
      }
    });
  });

  function showToast(msg) {
    let toast = document.getElementById("kc-toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "kc-toast";
      toast.className = "toast";
      document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(window.__kcToastTimer);
    window.__kcToastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
  }
});
