/* Interacciones visuales compartidas; no sustituyen las validaciones de Django. */
(() => {
  "use strict";
  const root = document.documentElement;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const themeButton = document.getElementById("theme-toggle");
  const theme = () => root.dataset.bsTheme === "dark" ? "dark" : "light";
  const swal = () => window.Swal;
  const popup = (options) => {
    if (swal()) return swal().fire({buttonsStyling:false, backdrop:!options.toast, customClass:{container:options.toast?"st-toast-container":"st-modal-container",popup:"st-alert",title:"st-alert-title",htmlContainer:"st-alert-copy",confirmButton:"st-confirm",cancelButton:"st-cancel",icon:"st-alert-icon",actions:"st-alert-actions",timerProgressBar:"st-alert-progress"}, showClass:{popup:"st-alert-in"},hideClass:{popup:"st-alert-out"}, ...options, didOpen:el=>{el.classList.toggle("st-destructive",options.confirmButtonColor==="#dc3545"); if(options.didOpen) options.didOpen(el);}});
    if (options.showCancelButton) return Promise.resolve({isConfirmed: window.confirm(options.title + "\n" + (options.text || ""))});
    if (!options.toast) window.alert([options.title,options.text].filter(Boolean).join("\n"));
    return Promise.resolve({isConfirmed:true});
  };
  const syncTheme = () => {
    if (!themeButton) return;
    const dark = theme() === "dark";
    themeButton.setAttribute("aria-label", dark ? "Activar modo claro" : "Activar modo oscuro");
    themeButton.title = themeButton.getAttribute("aria-label");
    themeButton.setAttribute("aria-pressed", String(dark));
  };
  syncTheme();
  let changing = false;
  themeButton?.addEventListener("click", async () => {
    if (changing) return;
    changing = true;
    const next = theme() === "dark" ? "light" : "dark";
    const apply = () => {
      root.dataset.bsTheme = next;
      try { localStorage.setItem("soporteti-theme", next); } catch (_) {}
      syncTheme();
    };
    try {
      if (document.startViewTransition && !reduced.matches) {
        const rect = themeButton.getBoundingClientRect();
        const x = rect.left + rect.width / 2, y = rect.top + rect.height / 2;
        const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
        root.classList.add("theme-reveal");
        try {
          const transition = document.startViewTransition(apply);
          await transition.ready;
          root.animate({clipPath:[`circle(0px at ${x}px ${y}px)`,`circle(${radius+4}px at ${x}px ${y}px)`]}, {duration:850,easing:"cubic-bezier(.22,.72,.22,1)",pseudoElement:"::view-transition-new(root)"});
          await transition.finished.catch(()=>{});
        } catch (_) { if(theme()!==next) apply(); }
        finally {root.classList.remove("theme-reveal");}
      } else if (!reduced.matches && themeButton) {
        const rect=themeButton.getBoundingClientRect();
        const x=rect.left+rect.width/2,y=rect.top+rect.height/2;
        const radius=Math.hypot(Math.max(x,innerWidth-x),Math.max(y,innerHeight-y));
        const veil=document.createElement("div");veil.className="theme-veil";veil.style.background=next==="dark"?"#111827":"#f4f6fa";document.body.append(veil);
        try {await veil.animate({clipPath:[`circle(0px at ${x}px ${y}px)`,`circle(${radius+4}px at ${x}px ${y}px)`]}, {duration:480,easing:"ease-in-out",fill:"forwards"}).finished;apply();await veil.animate({opacity:[1,0]},{duration:240,fill:"forwards"}).finished;} catch(_){apply();} finally{veil.remove();}
      } else { apply(); }
      themeButton.classList.remove("theme-pop");
      void themeButton.offsetWidth;
      themeButton.classList.add("theme-pop");
      popup({toast:true,position:"top-end",title:next === "dark" ? "Modo oscuro activado" : "Modo claro activado",icon:"success",showConfirmButton:false,timer:1550,timerProgressBar:true});
    } finally { changing=false; }
  });
  const menu = document.getElementById("menu-toggle");
  menu?.addEventListener("click", () => {
    const open = document.body.classList.toggle("menu-open");
    menu.setAttribute("aria-expanded",String(open));
  });
  document.querySelectorAll(".tablewrap table").forEach(table => table.classList.add("table","table-hover","align-middle","mb-0"));
  document.querySelectorAll("form input:not([type=hidden]):not([type=checkbox]), form textarea").forEach(el => el.classList.add("form-control"));
  document.querySelectorAll("form select").forEach(el => el.classList.add("form-select"));
  // Las confirmaciones solo afectan formularios marcados; CSRF y permisos siguen en servidor.
  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.dataset.confirm || form.dataset.confirmed === "1") return;
    event.preventDefault();
    if (form.dataset.confirming === "1") return;
    form.dataset.confirming = "1";
    try {
      const result = await popup({icon:"warning", title:form.dataset.confirmTitle || "Confirmar operación",text:form.dataset.confirm,showCancelButton:true,confirmButtonText:form.dataset.confirmLabel || "Confirmar",cancelButtonText:"Cancelar",reverseButtons:true,confirmButtonColor:"#dc3545",focusCancel:true});
      if (result.isConfirmed) {
        form.dataset.confirmed = "1";
        if (form.requestSubmit) form.requestSubmit(event.submitter || undefined);
        else HTMLFormElement.prototype.submit.call(form);
        delete form.dataset.confirmed;
      }
    } finally { delete form.dataset.confirming; }
  });
  // Los errores se mantienen al lado del campo y se resumen en SweetAlert2.
  const errors = [...document.querySelectorAll(".errorlist li")].map(el => el.textContent.trim()).filter(Boolean);
  let invalidShown = false;
  document.addEventListener("invalid", (event) => {
    if (!swal() || invalidShown) return;
    invalidShown = true;
    const field = event.target;
    const label = field.labels?.[0]?.textContent.trim() || "Campo obligatorio";
    popup({icon:"warning",title:"Revisa el formulario",text:label + ": " + field.validationMessage,confirmButtonText:"Entendido"}).then(() => {field.focus();invalidShown=false;});
  },true);
  async function showMessages(){
    if (!swal()) return; // Sin biblioteca, quedan visibles los avisos HTML nativos.
    for (const element of document.querySelectorAll("[data-message-level]")) {
      const level=element.dataset.messageLevel;
      const icon=({success:"success",error:"error",warning:"warning",info:"info"})[level] || "info";
      const message=element.textContent.trim();
      element.hidden=true;
      if (icon === "success" || icon === "info") {
        await popup({toast:true,position:"top-end",icon,title:message,showConfirmButton:false,timer:2500,timerProgressBar:true});
      } else {
        await popup({icon,title:icon==="error"?"No se pudo completar":"Atención",text:message,confirmButtonText:"Entendido"});
      }
    }
    if(errors.length) await popup({icon:"warning",title:"Revisa los datos",text:[...new Set(errors)].join("\n"),confirmButtonText:"Entendido"});
  }
  showMessages();
})();
