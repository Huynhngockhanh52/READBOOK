// The Account page (admin only), two tabs. "Tài khoản": one row per account; a class account (one per class, made
// here) has three switches saved at once (Đọc bản dịch, Xem slide, Tải PPTX), a new password, a lock and delete.
// Self-registered viewers only browse Management: they can only be deleted. Locking, a new password or deleting logs
// the class out of every machine at its next request. "Cấp chương" (account/grants.js): which chapters each class sees.
import { h, mount, storage, toast } from "../utils.js";
import { aapi } from "./api.js";
import { dropClass, renderGrants } from "./grants.js";
import { grantText } from "./picks.js";

const KIND = { admin: "Admin", class: "Lớp", viewer: "Viewer" };
const SWITCHES = [["learn", "is_learn", "Đọc", "Đọc bản dịch"], ["lecture", "is_lecture", "Slide", "Xem slide"],
  ["pptx", "can_pptx", "Tải PPTX", "Tải PPTX"]];

/** A small form in a dialog: `fields` = [{name, label, type}]. "submit" calls `onSubmit(values)`; when it fails the
 * dialog stays open with the error and what was typed. Resolves true once it went through, false when cancelled. */
function askForm(title, fields, submit, onSubmit) {
  return new Promise((done) => {
    const dlg = h("dialog", { class: "acc-dlg acc-form", "aria-labelledby": "acc-form-title" });
    const inputs = fields.map((f) => h("input", { name: f.name, type: f.type || "text", autocomplete: "off",
      spellcheck: "false", required: true, minlength: f.min || null }));
    const error = h("p", { class: "acc-form-error", role: "alert" });
    const go = h("button", { type: "submit", class: "btn primary" }, submit);
    const form = h("form", { method: "dialog" },
      fields.map((f, i) => h("label", { class: "acc-field" }, h("span", {}, f.label), inputs[i],
        f.hint ? h("small", { class: "muted" }, f.hint) : null)),
      fields.some((f) => f.type === "password") ? h("label", { class: "acc-show" },
        h("input", { type: "checkbox", onChange: (e) => inputs.forEach((x, i) => { if (fields[i].type === "password") x.type = e.target.checked ? "text" : "password"; }) }),
        "Hiện mật khẩu") : null,
      error,
      h("div", { class: "acc-dlg-foot" },
        h("button", { type: "button", class: "btn ghost", onClick: () => dlg.close() }, "Huỷ"),
        go));
    let result = false;
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const values = Object.fromEntries(inputs.map((x, i) => [x.name, fields[i].type === "password" ? x.value : x.value.trim()]));
      go.disabled = true;
      error.textContent = "";
      try {
        await onSubmit(values);
        result = true;
        dlg.close();
      } catch (err) {
        error.textContent = err.message;               // e.g. the name is taken: fix it, nothing to type again
        go.disabled = false;
      }
    });
    mount(dlg, h("div", { class: "acc-dlg-head" }, h("h2", { id: "acc-form-title" }, title)), form);
    dlg.addEventListener("close", () => { dlg.remove(); done(result); });
    document.body.append(dlg);
    dlg.showModal();
    inputs[0].focus();
  });
}

const TABS = [["accounts", "Tài khoản"], ["grants", "Cấp chương"]];
let tab = storage.get("accountTab", "accounts");

export function renderAccount(el) {
  const body = h("div", { class: "acc-tab-body" });
  const buttons = TABS.map(([name, label]) => h("button", { type: "button", class: "tr-tab", dataset: { tab: name },
    onClick: () => showTab(name) }, label));
  const showTab = (name, focusId = null) => {
    tab = name;
    storage.set("accountTab", name);
    for (const b of buttons) b.setAttribute("aria-pressed", String(b.dataset.tab === name));
    const pane = h("div");                            // a fresh pane: a tab still loading draws into a detached one
    mount(body, pane);
    if (name === "grants") renderGrants(pane, { focusId });
    else renderAccounts(pane, showTab);
  };
  mount(el,
    h("div", { class: "tr-head" },
      h("div", {}, h("p", { class: "eyebrow" }, "Account"), h("h1", {}, "Tài khoản"),
        h("p", { class: "muted acc-lead" }, "Mỗi lớp một tài khoản. Cấp chương nào thì lớp đó đọc được bản dịch và xem được slide của chương đó, chỉ xem, không sửa hay chạy được gì."))),
    h("div", { class: "tr-tabs acc-tabs", role: "group", "aria-label": "Trang Account" }, buttons),
    body);
  showTab(TABS.some(([n]) => n === tab) ? tab : "accounts");
}

/** Tab "Tài khoản": the table of accounts; `showTab("grants", id)` opens "Cấp chương" on that class. */
async function renderAccounts(el, showTab) {
  let rows = [];
  const body = h("tbody");
  const reload = async () => {
    try {
      rows = await aapi.list();
    } catch (err) {
      toast(err.message, { error: true });
    }
    paint();
  };
  const act = async (fn, done) => {
    try {
      await fn();
      if (done) toast(done);
    } catch (err) {
      toast(err.message, { error: true });
    }
    await reload();
  };

  const createClass = async () => {
    let name = "";
    const done = await askForm("Tạo tài khoản lớp", [
      { name: "username", label: "Tên đăng nhập", hint: "3–32 ký tự không dấu: chữ, số, . _ - (ví dụ lop-ai-k45)" },
      { name: "password", label: "Mật khẩu", type: "password", min: 8, hint: "Ít nhất 8 ký tự. Bạn giao mật khẩu này cho lớp." },
    ], "Tạo", async (v) => { await aapi.create(v.username, v.password); name = v.username; });
    if (done) act(async () => {}, `Đã tạo tài khoản ${name}. Bấm "Cấp chương" để chọn chương lớp được xem.`);
  };
  const newPassword = async (a) => {
    const done = await askForm(`Đổi mật khẩu cho ${a.username}`, [
      { name: "password", label: "Mật khẩu mới", type: "password", min: 8, hint: "Ít nhất 8 ký tự. Các máy đang dùng tài khoản này sẽ bị đăng xuất." },
    ], "Đổi mật khẩu", (v) => aapi.password(a.id, v.password));
    if (done) toast(`Đã đổi mật khẩu cho ${a.username}.`);
  };

  function switchCell(a, [field, flag, , label]) {
    if (a.kind !== "class") return h("td", { class: "acc-sw muted" }, a.kind === "admin" ? "✓" : "–");
    const box = h("input", { type: "checkbox", checked: a[field], "aria-label": `${label} cho ${a.username}` });
    box.addEventListener("change", async () => {
      box.disabled = true;
      try {
        Object.assign(a, await aapi.patch(a.id, { [flag]: box.checked }));
        toast(`${label}: ${box.checked ? "bật" : "tắt"} cho ${a.username}.`);
      } catch (err) {
        box.checked = !box.checked;                    // the switch goes back to what is saved
        toast(err.message, { error: true });
      } finally {
        box.disabled = false;
      }
    });
    return h("td", { class: "acc-sw" }, box);
  }

  function actions(a) {
    if (a.kind === "admin") return h("td", { class: "acc-acts muted" }, "Đổi mật khẩu admin bằng dòng lệnh");
    const remove = h("button", { type: "button", class: "btn ghost small acc-del", onClick: () =>
      confirm(`Xoá tài khoản ${a.username}? Không lấy lại được; các máy đang dùng tài khoản này bị đăng xuất.`) &&
      act(async () => { await aapi.remove(a.id); dropClass(a.id); }, `Đã xoá ${a.username}.`) }, "Xoá");
    if (a.kind !== "class") return h("td", { class: "acc-acts" }, remove);
    return h("td", { class: "acc-acts" },
      h("button", { type: "button", class: "btn small primary", onClick: () => showTab("grants", a.id) }, "Cấp chương"),
      h("button", { type: "button", class: "btn ghost small", onClick: () => newPassword(a) }, "Đổi mật khẩu"),
      h("button", { type: "button", class: "btn ghost small", onClick: () => act(() => aapi.patch(a.id, { locked: !a.locked }),
        a.locked ? `Đã mở khoá ${a.username}.` : `Đã khoá ${a.username}: các máy đang vào bị đăng xuất.`) }, a.locked ? "Mở khoá" : "Khoá"),
      remove);
  }

  function row(a) {
    const seen = a.kind === "class" ? grantText(a.books, a.chapters) : a.kind === "admin" ? "Tất cả" : "Chỉ danh mục";
    return h("tr", { class: `acc-row ${a.kind}${a.locked ? " locked" : ""}` },
      h("td", { class: "acc-name" }, h("strong", {}, a.username), a.locked ? h("span", { class: "acc-lock" }, "Đang khoá") : null),
      h("td", {}, h("span", { class: `acc-kind ${a.kind}` }, KIND[a.kind])),
      SWITCHES.map((s) => switchCell(a, s)),
      h("td", { class: a.kind === "class" && !a.chapters ? "acc-seen muted" : "acc-seen" }, seen),
      actions(a));
  }

  function paint() {
    const classes = rows.filter((a) => a.kind === "class").length;
    mount(body, rows.map(row));
    note.textContent = classes ? `${classes} tài khoản lớp` : "Chưa có tài khoản lớp nào. Bấm + Tạo tài khoản lớp.";
  }

  const note = h("span", { class: "muted" });
  mount(el,
    h("div", { class: "tr-table-head acc-table-head" }, note,
      h("button", { type: "button", class: "btn primary", onClick: createClass }, "+ Tạo tài khoản lớp")),
    h("div", { class: "tr-table-wrap" },
      h("table", { class: "tr-table acc-table" },
        h("thead", {}, h("tr", {},
          h("th", {}, "Tài khoản"), h("th", {}, "Loại"),
          SWITCHES.map(([, , head, label]) => h("th", { class: "acc-sw", title: label }, head)),
          h("th", {}, "Được xem"), h("th", {}, ""))),
        body)));
  await reload();
}
