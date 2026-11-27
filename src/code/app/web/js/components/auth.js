// Login / register screen. New accounts are viewers: they can browse the catalogue but not open or edit books.
import { api } from "../api.js";
import { h, mount } from "../utils.js";

/** Shows the screen and resolves with { username, role } once the person is logged in. */
export function showAuth(root) {
  return new Promise((resolve) => {
    let mode = "login";
    const user = h("input", { type: "text", autocomplete: "username", required: true, minlength: 3, "aria-label": "Tên đăng nhập" });
    const pass = h("input", { type: "password", autocomplete: "current-password", required: true, minlength: 8, "aria-label": "Mật khẩu" });
    const error = h("p", { class: "auth-error", role: "alert" });
    const submit = h("button", { class: "btn primary", type: "submit" });
    const note = h("p", { class: "auth-note" });
    const tabs = h("div", { class: "seg auth-tabs", role: "tablist" },
      h("button", { type: "button", "data-mode": "login", onClick: () => setMode("login") }, "Đăng nhập"),
      h("button", { type: "button", "data-mode": "register", onClick: () => setMode("register") }, "Đăng ký"));

    function setMode(next) {
      mode = next;
      submit.textContent = mode === "login" ? "Đăng nhập" : "Tạo tài khoản";
      pass.autocomplete = mode === "login" ? "current-password" : "new-password";
      note.textContent = mode === "login"
        ? "Chưa có tài khoản? Chọn Đăng ký."
        : "Tài khoản mới chỉ được xem danh mục sách, không mở hay sửa được sách. Mật khẩu ít nhất 8 ký tự.";
      tabs.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
      error.textContent = "";
    }

    const form = h("form", {
      class: "auth-card",
      onSubmit: async (e) => {
        e.preventDefault();
        submit.disabled = true;
        error.textContent = "";
        try {
          const me = mode === "login" ? await api.login(user.value.trim(), pass.value)
            : await api.register(user.value.trim(), pass.value);
          root.hidden = true;
          document.body.classList.remove("locked");
          resolve(me);
        } catch (err) {
          error.textContent = err.message;
        } finally {
          submit.disabled = false;
        }
      },
    },
      h("div", { class: "auth-brand" }, h("span", { class: "logo", "aria-hidden": "true" }, h("i"), h("i"), h("i")), "Thư viện"),
      tabs,
      h("label", {}, h("span", {}, "Tên đăng nhập"), user),
      h("label", {}, h("span", {}, "Mật khẩu"), pass),
      error, submit, note);

    setMode("login");
    mount(root, form);
    document.body.classList.add("locked");
    root.hidden = false;
    user.focus();
  });
}
