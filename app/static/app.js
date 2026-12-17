"use strict";
const $ = id => document.getElementById(id);
const fields = $("editor").elements;
let current = null, pages = [], timer, requestNumber = 0;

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
  for (const id of ["editor", "article", "catalog"]) $(id).hidden = id !== name;
  $("actions").hidden = name !== "article";
  $("crumbs").textContent = current?.path || "База знаний";
  document.title = (current?.title || "База знаний") + " · MiniWiki";
}

function results(items) {
  $("results").replaceChildren();
  if (!items.length) $("results").append(node("p", "Здесь пока нет страниц.", "muted"));
  for (const page of items) {
    const a = link(page, "", "result");
    a.append(node("strong", page.title), node("small", page.path));
    $("results").append(a);
  }
}

async function load() {
  const number = ++requestNumber;
  const path = decodeURIComponent(location.hash.slice(1) || "/");
  const list = await api("pages");
  const item = list.find(p => p.path === path);
  const page = item ? await api("pages/" + item.id) : null;
  if (number !== requestNumber) return;
  current = page;
  pages = list;
  $("count").textContent = pages.length;
  $("tree").replaceChildren(...pages.map(p => link(p, p.title, p.id === page?.id ? "active" : "")));
  if (!page) {
    view("catalog");
    results(pages);
    if (path !== "/") notify("Страница не найдена или недоступна");
    return;
  }
  view("article");
  $("heading").textContent = page.title;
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
window.addEventListener("hashchange", load);
load();
