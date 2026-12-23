"use strict";
const get = (id) => document.getElementById(id);
const cfg = window.NWAA_LINKS || {};
function respondent(s) {
  try {
    const u = new URL(s);
    if (u.protocol !== "https:" || u.username || u.password) return "";
    if (
      (u.host === "forms.gle" && /^\/[\w-]+\/?$/.test(u.pathname)) ||
      (u.host === "docs.google.com" &&
        /^\/forms\/d\/(e\/)?[\w-]+\/viewform\/?$/.test(u.pathname))
    )
      return u.origin + u.pathname;
  } catch {}
  return "";
}
document.querySelectorAll("img[data-art]").forEach((im) => {
  const show = () => {
    if (im.naturalWidth) im.classList.add("ready");
  };
  im.onload = show;
  show();
});
const form = respondent(cfg.application);
if (form) {
  get("closed").hidden = true;
  document.querySelectorAll("[data-apply]").forEach((a) => {
    a.href = form;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.textContent = "Apply now ↗";
    a.hidden = false;
  });
}
const titles = [
  "Airway management",
  "Breathing and ventilation",
  "Circulation and haemodynamics",
  "Advanced cardiology",
];
const starts = [1, 26, 46, 74, 110];
const links = [...document.querySelectorAll("[data-course]")];
const reader = get("reader"),
  img = get("pageImage");
const configured =
  /^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(cfg.project) &&
  /^sb_publishable_[\w-]+$/.test(cfg.publishableKey);
const client =
  configured && window.supabase
    ? window.supabase.createClient(cfg.project, cfg.publishableKey, {
        auth: {
          persistSession: true,
          storage: sessionStorage,
          detectSessionInUrl: false,
        },
      })
    : null;
let uid = "",
  profile = null,
  progress = {},
  scores = [],
  exams = {},
  page = 0,
  moduleIndex = 0,
  epoch = 0,
  sequence = 0,
  blobURL = "",
  writes = Promise.resolve();
const put = (id, s) => (get(id).textContent = s);
const show = (id, on) => (get(id).hidden = !on);
const passed = (i) => scores.some((r) => r.module === i + 1 && r.score >= 8);
const unlocked = (i) =>
  !!profile && titles.slice(0, i).every((_, k) => passed(k));
const lesson = (i) =>
  "#lesson-" + (i + 1) + "-" + (progress[i + 1] || starts[i]);
function discard() {
  ++sequence;
  if (blobURL) URL.revokeObjectURL(blobURL);
  blobURL = "";
  img.removeAttribute("src");
  img.hidden = true;
  get("exam").removeAttribute("href");
  show("exam", false);
  show("check", false);
}
function reset() {
  epoch++;
  discard();
  uid = "";
  profile = null;
  progress = {};
  scores = [];
  exams = {};
  page = 0;
  reader.hidden = true;
  get("marks").replaceChildren();
  get("change").reset();
  get("sign").reset();
  for (const id of [
    "hello",
    "network",
    "advice",
    "saved",
    "changed",
    "notice",
    "total",
  ])
    put(id, "");
  show("dashboard", false);
  show("personal", false);
  show("loginPanel", true);
  put("entry", "Sign in");
  put("heroCTA", "Sign in →");
  links.forEach((a) => {
    a.href = "#account";
    a.removeAttribute("aria-disabled");
    a.textContent = "Sign in →";
  });
}
function draw() {
  const count = titles.filter((_, i) => passed(i)).length;
  const pending = titles.findIndex((_, i) => !passed(i));
  put("total", count + " of 4 modules passed");
  get("passed").value = count;
  put(
    "advice",
    pending < 0
      ? "Pilot complete. Review your lessons while Modules 5–11 are prepared."
      : "Next up · " + titles[pending],
  );
  get("continue").href = pending < 0 ? "#modules" : lesson(pending);
  put(
    "continue",
    pending < 0
      ? "Review modules →"
      : progress[pending + 1]
        ? "Resume lesson →"
        : "Start lesson →",
  );
  get("marks").replaceChildren();
  links.forEach((a, i) => {
    const can = unlocked(i),
      seen = progress[i + 1],
      done = passed(i);
    if (can) {
      a.href = lesson(i);
      a.removeAttribute("aria-disabled");
      a.textContent = done
        ? "Review lesson →"
        : seen
          ? "Resume · Page " + (seen - starts[i] + 1) + " →"
          : "Start lesson →";
    } else {
      a.removeAttribute("href");
      a.setAttribute("aria-disabled", "true");
      a.textContent = "Locked · Pass Module " + i;
    }
    const card = document.createElement("article");
    function add(tag, s) {
      const node = document.createElement(tag);
      node.textContent = s;
      card.append(node);
    }
    add("h3", i + 1 + ". " + titles[i]);
    const history = scores.filter((r) => r.module === i + 1);
    add(
      "b",
      done
        ? "Passed"
        : !can
          ? "Locked"
          : history.length
            ? history[0].score == null
              ? "Awaiting marking"
              : "Retake required"
            : seen
              ? "In progress"
              : "Not started",
    );
    for (const r of history) {
      add(
        "small",
        new Date(r.recorded).toLocaleDateString("en-GB") +
          " · " +
          (r.score == null ? "Pending" : r.score + "/10"),
      );
      if (r.feedback) add("p", r.feedback);
    }
    get("marks").append(card);
  });
}
async function sync() {
  const ticket = ++epoch;
  try {
    await writes;
    const { data, error } = await client.auth.getUser();
    if (ticket !== epoch) return;
    if (error || !data.user) throw Error();
    const who = data.user.id;
    const info = await Promise.all(
      ["trainees", "bookmarks", "results", "exams"].map((t) => {
        let q = client.from(t).select("*");
        if (t === "results") q = q.order("id", { ascending: false });
        return q;
      }),
    );
    if (ticket !== epoch) return;
    if (info.some((q) => q.error)) throw Error();
    const [people, seen, marks, forms] = info.map((q) => q.data);
    if (!people.length || people[0].id !== who) {
      await leave(
        "This account needs staff approval. Contact your instructor.",
      );
      return;
    }
    uid = who;
    profile = people[0];
    progress = Object.fromEntries(seen.map((b) => [b.module, b.page]));
    scores = marks;
    exams = Object.fromEntries(forms.map((f) => [f.module, f.respondent_url]));
    show("dashboard", true);
    show("personal", true);
    show("loginPanel", false);
    put("hello", "Welcome, " + profile.username);
    put("network", "");
    put("entry", "Dashboard");
    put("heroCTA", "My dashboard →");
    draw();
    route();
  } catch {
    if (ticket === epoch) {
      reset();
      put(
        "notice",
        "Unable to load your account. Check your connection and sign in again.",
      );
      location.hash = "account";
    }
  }
}
async function leave(message) {
  reset();
  location.hash = "account";
  try {
    await client.auth.signOut({ scope: "local" });
  } catch {}
  sessionStorage.removeItem(
    "sb-" + new URL(cfg.project).hostname.split(".")[0] + "-auth-token",
  );
  put("notice", message);
}
get("sign").onsubmit = async (e) => {
  e.preventDefault();
  if (!client) return;
  const id = get("username").value.trim().toLowerCase(),
    password = get("password").value;
  const email = id.includes("@")
    ? id
    : cfg.usernameDomain && /^[a-z0-9_]{3,20}$/.test(id)
      ? id + "@" + cfg.usernameDomain
      : "";
  if (!email) {
    put("notice", "Use the academy email supplied by staff.");
    return;
  }
  get("enter").disabled = true;
  put("notice", "Signing in…");
  try {
    const { error } = await client.auth.signInWithPassword({ email, password });
    if (error) throw Error();
    get("sign").reset();
    await sync();
    get("account").scrollIntoView();
  } catch {
    put("notice", "Sign-in unsuccessful. Check your details or contact staff.");
    get("password").value = "";
  } finally {
    get("enter").disabled = false;
  }
};
get("logout").onclick = () => leave("Signed out on this browser tab.");
get("refresh").onclick = () => {
  put("network", "Refreshing…");
  sync();
};
get("change").onsubmit = async (e) => {
  e.preventDefault();
  const form = e.target;
  const pw = get("fresh").value;
  if (pw !== get("again").value || pw === get("old").value) {
    put("changed", "Choose a new password and match both entries.");
    return;
  }
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    const u = await client.auth.getUser();
    if (u.error || u.data.user.id !== uid) throw Error();
    const r = await client.auth.signInWithPassword({
      email: u.data.user.email,
      password: get("old").value,
    });
    if (r.error) throw Error();
    const result = await client.auth.updateUser({ password: pw });
    if (result.error) throw Error();
    put("changed", "Password updated.");
  } catch {
    put(
      "changed",
      "Could not change password. Check your current password and retry.",
    );
  } finally {
    form.reset();
    button.disabled = false;
  }
};
function move(p) {
  location.hash = "lesson-" + (moduleIndex + 1) + "-" + p;
}
async function load(n) {
  discard();
  const serial = sequence,
    who = uid,
    mod = moduleIndex + 1;
  show("retry", false);
  show("waiting", true);
  put("waiting", "Loading lesson…");
  put("saved", "");
  try {
    const { data, error } = await client.storage
      .from("academy-slides")
      .download("hems" + String(n).padStart(3, "0") + ".png");
    if (serial !== sequence) return;
    if (error || !data) throw Error();
    blobURL = URL.createObjectURL(data);
    img.src = blobURL;
    await img.decode();
    if (serial !== sequence) return;
    img.hidden = false;
    show("waiting", false);
    if (n === starts[mod] - 1) {
      show("check", true);
      const exam = respondent(exams[mod]);
      show("exam", !!exam);
      show("notYet", !exam);
      if (exam) {
        get("exam").href = exam;
        put("exam", "Open Module " + mod + " exam ↗");
      }
    }
    put("saved", "Saving…");
    writes = writes
      .then(async () => {
        if (who !== uid) return;
        const r = await client
          .from("bookmarks")
          .upsert(
            { trainee: who, module: mod, page: n },
            { onConflict: "trainee,module" },
          );
        if (r.error) throw Error();
        if (who === uid) {
          progress[mod] = n;
          draw();
          if (serial === sequence) put("saved", "Page saved to your account.");
        }
      })
      .catch(() => {
        if (serial === sequence)
          put("saved", "Page not saved. Reconnect and revisit this page.");
      });
  } catch {
    if (serial === sequence) {
      put(
        "waiting",
        "Could not open this page. Check your connection or ask your instructor.",
      );
      show("retry", true);
    }
  }
}
function route() {
  const m = /^#lesson-([1-4])-(\d{1,3})$/.exec(location.hash);
  if (!m || !unlocked(+m[1] - 1)) {
    discard();
    page = 0;
    reader.hidden = true;
    if (m) {
      location.hash = "account";
      if (profile) put("network", "Pass the earlier modules first.");
    }
    return;
  }
  moduleIndex = +m[1] - 1;
  const first = starts[moduleIndex],
    last = starts[moduleIndex + 1] - 1;
  page = Math.min(last, Math.max(first, +m[2]));
  reader.hidden = false;
  put("lessonTitle", titles[moduleIndex]);
  put(
    "where",
    "Module " +
      (moduleIndex + 1) +
      " · Page " +
      (page - first + 1) +
      " of " +
      (last - first + 1),
  );
  get("prev").disabled = page === first;
  show("next", page !== last);
  get("position").max = last - first + 1;
  get("position").value = page - first + 1;
  get("jump").replaceChildren();
  for (let j = first; j <= last; j++)
    get("jump").add(
      new Option("Page " + (j - first + 1), j, false, j === page),
    );
  img.alt = "Ready to HEMS · PDF page " + page;
  get("frame").classList.remove("zoom");
  put("zoom", "Zoom in");
  load(page);
  reader.scrollIntoView({ behavior: "instant" });
}
get("retry").onclick = route;
get("prev").onclick = () => move(page - 1);
get("next").onclick = () => move(page + 1);
get("jump").onchange = (e) => move(+e.target.value);
get("zoom").onclick = (e) => {
  e.target.textContent = get("frame").classList.toggle("zoom")
    ? "Fit to screen"
    : "Zoom in";
};
addEventListener("hashchange", () => {
  route();
  const target = get(location.hash.slice(1));
  if (target) target.scrollIntoView();
});
addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
reset();
if (!cfg.usernameDomain) document.querySelector("label[for=username]").textContent = "Academy email";
if (!client) {
  put(
    "notice",
    "Trainee sign-in is awaiting setup. No details can be submitted.",
  );
  get("sign")
    .querySelectorAll("input,button")
    .forEach((e) => (e.disabled = true));
} else {
  client.auth.onAuthStateChange((event) => {
    if (event === "SIGNED_OUT") reset();
  });
  client.auth.getSession().then(({ data }) => {
    if (data.session) sync();
    else route();
  });
}

const cases = [
  [
    "Your team wants to review airway equipment. Where should they start?",
    [
      "Advanced cardiology",
      "Airway management",
      "Circulation and haemodynamics",
    ],
    1,
    "Module 1 introduces airway equipment and terminology.",
  ],
  [
    "Which lesson would you open to review a capnography waveform?",
    ["Breathing and ventilation", "Advanced cardiology", "Airway management"],
    0,
    "Module 2 covers respiratory mechanics and capnography.",
  ],
  [
    "Which topic belongs in the circulation module?",
    ["ECG lead groups", "Airway equipment", "Tissue perfusion"],
    2,
    "Module 3 covers cardiac output, perfusion and shock.",
  ],
  [
    "Your instructor asks you to revisit cardiac conduction. Which module should you open?",
    ["Module 4", "Module 1", "Module 2"],
    0,
    "Advanced cardiology is the fourth module.",
  ],
];
let step = 0,
  points = 0;
const el = (id) => document.getElementById(id),
  forward = el("nextPractice");
function practice() {
  let [prompt, options, correct, explanation] = cases[step];
  el("step").textContent =
    "Course tour  /  " + (step + 1) + " of " + cases.length;
  el("question").textContent = prompt;
  el("response").textContent = "";
  el("answers").replaceChildren();
  forward.hidden = true;
  options.forEach((name, i) => {
    const b = document.createElement("button");
    b.className = "choice";
    b.textContent = name;
    b.onclick = () => {
      const ok = i === correct;
      if (ok) points++;
      const all = el("answers").children;
      for (const a of all) a.disabled = true;
      all[correct].classList.add("correct");
      if (!ok) b.classList.add("missed");
      const last = step === cases.length - 1;
      el("response").textContent =
        (ok ? "Correct. " : "Try reviewing this topic. ") +
        explanation +
        (last ? " You scored " + points + " out of " + cases.length + "." : "");
      forward.textContent = last ? "Try again" : "Next question →";
      forward.hidden = false;
      forward.focus({ preventScroll: true });
    };
    el("answers").append(b);
  });
}
forward.onclick = () => {
  step++;
  if (step === cases.length) {
    step = 0;
    points = 0;
  }
  practice();
  el("question").focus({ preventScroll: true });
};
practice();
