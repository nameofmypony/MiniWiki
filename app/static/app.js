"use strict";
const $ = id => document.getElementById(id);
const fields = $("editor").elements;
let current = null, pages = [], timer, requestNumber = 0, account = null;

function node(tag, text, cls = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = cls;
  return element;
}

function notify(message) {
  $("notice").textContent = message;
  $("notice").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => $("notice").hidden = true, 5000);
}

async function api(url, method = "GET", data) {
  const response = await fetch("/api/" + url, {
    method, headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)
  });
  if (response.status === 204) return;
  const result = await response.json();
  if (response.status === 401 && url !== "login") {
    signIn();
    if (url === "me") return null;
  }
  if (!response.ok) {
    const detail = result.detail;
    throw new Error(Array.isArray(detail) ? detail[0].msg.replace("Value error, ", "") : detail);
  }
  return result;
}
window.addEventListener("unhandledrejection", e => notify(e.reason.message));

function link(page, label, cls = "") {
  const a = node("a", label, cls);
  a.href = "#" + page.path;
  a.title = page.path;
  return a;
}

function view(name) {
  for (const id of ["editor", "article", "catalog", "user-form"]) $(id).hidden = id !== name;
  $("actions").hidden = name !== "article" || account.role === "reader";
  $("crumbs").textContent = current?.path || "База знаний";
  document.title = (current?.title || "База знаний") + " · MiniWiki";
}

function tree(items) {
  const roots = new Map();
  for (const page of items) {
    let level = roots, branch;
    for (const part of page.path.slice(1).split("/")) {
      if (!level.has(part)) level.set(part, {children: new Map()});
      branch = level.get(part);
      level = branch.children;
    }
    branch.page = page;
  }
  function draw(level, parent) {
    for (const [part, {page, children}] of level) {
      const title = page ? link(page, page.title, page.id === current?.id ? "active" : "")
                         : node("span", part);
      if (!children.size) {
        parent.append(title);
        continue;
      }
      const box = document.createElement("details");
      box.open = true;
      const summary = document.createElement("summary");
      summary.append(title);
      const nested = node("div", "", "children");
      draw(children, nested);
      box.append(summary, nested);
      parent.append(box);
    }
  }
  $("tree").replaceChildren();
  draw(roots, $("tree"));
}

function badges(tags) {
  return tags.map(tag => node("span", tag, tag === "public" ? "tag public" : "tag"));
}

function results(items) {
  $("results").replaceChildren();
  if (!items.length) $("results").append(node("p", pages.length ? "Ничего не найдено." : "Здесь пока нет страниц.", "muted"));
  for (const page of items) {
    const a = link(page, "", "result");
    const line = node("div", "", "row");
    line.append(node("strong", page.title), ...badges(page.tags));
    a.append(line, node("small", page.path));
    $("results").append(a);
  }
}

let searchTimer, searchId = 0;
function search() {
  const id = ++searchId;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    const params = new URLSearchParams({q: $("search").value, tag: $("filter").value});
    const found = await api("pages?" + params);
    if (id === searchId) results(found);
  }, 160);
}
$("search").oninput = search;
$("filter").onchange = search;

async function load() {
  if (!account) return;
  const number = ++requestNumber;
  ++searchId;
  const path = decodeURIComponent(location.hash.slice(1) || "/");
  const list = await api("pages");
  const item = list.find(p => p.path === path);
  const page = item ? await api("pages/" + item.id) : null;
  if (number !== requestNumber) return;
  current = page;
  pages = list;
  $("count").textContent = pages.length;
  tree(pages);
  if (!page) {
    view("catalog");
    $("search").value = "";
    $("filter").replaceChildren(new Option("Все теги", ""));
    const tags = [...new Set(pages.flatMap(p => p.tags))].sort();
    for (const tag of tags) $("filter").add(new Option(tag, tag));
    results(pages);
    if (path !== "/") notify("Страница не найдена или недоступна");
    return;
  }
  view("article");
  $("heading").textContent = page.title;
  $("labels").replaceChildren(...badges(page.tags));
  const date = new Date(page.updated.replace(" ", "T") + "Z");
  $("updated").textContent = "Обновлено: " + date.toLocaleString("ru-RU");
  $("content").innerHTML = page.html;
}

let previewTimer, draftNumber = 0;
function preview() {
  const number = ++draftNumber;
  clearTimeout(previewTimer);
  previewTimer = setTimeout(async () => {
    const value = await api("preview", "POST", {markdown: fields.markdown.value});
    if (number === draftNumber) $("preview").innerHTML = value.html;
  }, 200);
}

function edit(page) {
  current = page;
  view("editor");
  $("editor-title").textContent = page ? "Редактирование" : "Новая страница";
  for (const key of ["title", "path", "markdown"]) fields[key].value = page?.[key] || "";
  fields.tags.value = page?.tags.join(", ") || "";
  $("preview").replaceChildren();
  fields.title.focus();
  preview();
}

$("new").onclick = () => edit(null);
$("edit").onclick = () => edit(current);
$("cancel").onclick = load;
fields.markdown.oninput = preview;
$("editor").onsubmit = async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target));
  data.tags = data.tags.split(",").map(tag => tag.trim()).filter(Boolean);
  const page = current ? await api("pages/" + current.id, "PUT", data)
                       : await api("pages", "POST", data);
  history.replaceState(null, "", "#" + page.path);
  await load();
};
$("delete").onclick = async () => {
  if (!confirm(`Удалить страницу «${current.title}»?`)) return;
  await api("pages/" + current.id, "DELETE");
  location.hash = "/";
};
function signIn() {
  account = null;
  $("workspace").hidden = true;
  $("welcome").hidden = false;
  $("login").reset();
  $("login").elements.username.focus();
}

async function start(user) {
  if (!user) return;
  account = user;
  $("welcome").hidden = true;
  $("workspace").hidden = false;
  $("admin").hidden = user.role !== "admin";
  $("new").hidden = user.role === "reader";
  $("account").textContent = user.username + " · " + user.role;
  await load();
}

$("login").onsubmit = async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target));
  const user = await api("login", "POST", data);
  event.target.reset();
  await start(user);
};
$("logout").onclick = async () => {
  await api("logout", "POST");
  location.replace("/");
};
$("add-user").onclick = () => {
  $("user-form").reset();
  view("user-form");
};
$("cancel-user").onclick = load;
$("user-form").onsubmit = async event => {
  event.preventDefault();
  const user = await api("users", "POST", Object.fromEntries(new FormData(event.target)));
  event.target.reset();
  notify("Создан пользователь " + user.username);
  await load();
};
document.querySelectorAll('a[href="#/"]').forEach(a => a.onclick = event => {
  if (location.hash === "#/") {
    event.preventDefault();
    load();
  }
});
window.addEventListener("hashchange", load);
api("me").then(start);
