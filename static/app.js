const $ = id => document.getElementById(id);
let chosen = null;

function setFile(f) {
  if (!f) return;
  chosen = f;
  $("dropTitle").textContent = f.name;
  $("dropSub").textContent = "Click to choose a different file";
  $("go").disabled = false;
  $("status").textContent = "";
  $("status").className = "";
}

const drop = $("drop");
drop.addEventListener("click", () => $("file").click());
drop.addEventListener("keydown", e => {
  if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("file").click(); }
});
$("file").addEventListener("change", e => setFile(e.target.files[0]));
["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", e => setFile(e.dataTransfer.files[0]));

$("go").addEventListener("click", async () => {
  if (!chosen) return;
  const st = $("status");
  const btn = $("go");
  btn.disabled = true;
  st.className = "";
  st.textContent = "Converting...";

  const fd = new FormData();
  fd.append("file", chosen);
  fd.append("country_code", $("cc").value);
  fd.append("dedupe", $("dedupe").checked ? "1" : "0");
  fd.append("helpline_on", $("helpOn").checked ? "1" : "0");
  fd.append("helpline_prefixes", $("helpPre").value);
  fd.append("landline_on", $("landOn").checked ? "1" : "0");
  fd.append("landline_prefixes", $("landPre").value);
  fd.append("len_on", $("lenOn").checked ? "1" : "0");
  fd.append("max_len", $("maxLen").value);

  try {
    const res = await fetch("/convert", { method: "POST", body: fd });
    if (!res.ok) {
      let msg = "Conversion failed.";
      try { msg = (await res.json()).error || msg; } catch (_) {}
      st.className = "err";
      st.textContent = msg;
      return;
    }
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = chosen.name.replace(/\.[^.]+$/, "") + ".xlsx";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    st.className = "ok";
    st.textContent = res.headers.get("X-Contacts-Read") + " contacts read, " +
      res.headers.get("X-Numbers-Written") + " numbers saved. Helpline removed: " +
      res.headers.get("X-Helpline-Removed") + ", landline removed: " +
      res.headers.get("X-Landline-Removed") + ", wrong length removed: " +
      res.headers.get("X-Toolong-Removed") + ". Download started.";
  } catch (err) {
    st.className = "err";
    st.textContent = "Could not reach the server. Is the app still running?";
  } finally {
    btn.disabled = false;
  }
});
