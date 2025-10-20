// простая клиентская проверка перед отправкой
const form = document.getElementById("productForm");
const serverStatus = document.getElementById("serverStatus");

// хелперы
function setError(id, msg) { document.getElementById("err-" + id).textContent = msg || ""; }
function clearAllErrors() {
  ["name","price","category","sku","release_date","rating"].forEach(f => setError(f, ""));
  serverStatus.textContent = "";
  serverStatus.className = "";
}

function twoDecimalsOk(str) {
  if (!str.includes(".")) return true;
  const [, frac] = str.split(".");
  return frac.length <= 2;
}

// отрицательный тест: намеренно плохие значения
document.getElementById("btnBad").addEventListener("click", () => {
  document.getElementById("name").value = "**";
  document.getElementById("price").value = "0.999";
  document.getElementById("category").value = "";
  document.getElementById("sku").value = "ab-12";
  // завтрашняя дата
  const dt = new Date(Date.now() + 24*3600*1000);
  document.getElementById("release_date").value = dt.toISOString().slice(0,10);
  document.getElementById("rating").value = "9";
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAllErrors();

  // HTML5 built-in constraints
  if (!form.checkValidity()) {
    // пробежимся и покажем, что именно
    const fields = ["name","price","category","sku","release_date","rating"];
    fields.forEach((f) => {
      const el = document.getElementById(f);
      if (!el.checkValidity()) {
        setError(f, el.validationMessage);
      }
    });
    return;
  }

  // доп. проверка цены на число с <=2 знаками
  const price = document.getElementById("price").value;
  if (!twoDecimalsOk(price)) {
    setError("price", "no more than 2 decimals");
    return;
  }

  // проверка даты не в будущем
  const rd = document.getElementById("release_date").value;
  const today = new Date().toISOString().slice(0,10);
  if (rd > today) {
    setError("release_date", "cannot be in the future");
    return;
  }

  // отправка на сервер
  const data = new FormData(form);
  const resp = await fetch("/submit", { method: "POST", body: data });
  const json = await resp.json();

  if (!json.ok) {
    serverStatus.className = "error";
    serverStatus.textContent = "server validation failed";
    if (json.errors) {
      Object.entries(json.errors).forEach(([field, msg]) => setError(field, msg));
    }
  } else {
    serverStatus.className = "ok";
    serverStatus.textContent = "server validation passed: " + JSON.stringify(json.data);
    form.reset();
  }
});