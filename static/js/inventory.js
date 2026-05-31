/* ────────────────────────────────────────────
   EStoquis — inventory.js
   ──────────────────────────────────────────── */

function getCsrf() {
  return (typeof CSRF_TOKEN !== "undefined")
    ? CSRF_TOKEN
    : document.cookie.split("; ").find(r => r.startsWith("csrftoken="))?.split("=")[1] ?? "";
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrf() },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

function msg(el, text, isError = false) {
  el.textContent = text;
  el.style.color = isError ? "#f87171" : "#4ade80";
}

// ── Página: items.html ──────────────────────────────────────────────────────

const btnNew    = document.getElementById("btn-new-item");
const formPanel = document.getElementById("form-new-item");
const btnCancel = document.getElementById("btn-cancel-item");
const btnSave   = document.getElementById("btn-save-item");
const formMsg   = document.getElementById("form-msg");

if (btnNew) {
  btnNew.addEventListener("click", () => {
    formPanel.style.display = formPanel.style.display === "none" ? "block" : "none";
  });
}
if (btnCancel) {
  btnCancel.addEventListener("click", () => { formPanel.style.display = "none"; });
}
if (btnSave) {
  btnSave.addEventListener("click", async () => {
    const sku  = document.getElementById("f-sku").value.trim();
    const name = document.getElementById("f-name").value.trim();
    if (!sku || !name) { msg(formMsg, "SKU e Nome são obrigatórios.", true); return; }

    const payload = {
      sku,
      name,
      description: document.getElementById("f-desc").value,
      quantity:    parseInt(document.getElementById("f-qty").value) || 0,
      min_quantity:parseInt(document.getElementById("f-min-qty").value) || 0,
      unit_price:  document.getElementById("f-price").value || null,
      category_id: document.getElementById("f-category").value || null,
      supplier_id: document.getElementById("f-supplier").value || null,
    };

    const { ok, data } = await apiFetch("/inventory/api/items/", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    if (ok) {
      msg(formMsg, "Produto criado! Recarregando...");
      setTimeout(() => location.reload(), 800);
    } else {
      msg(formMsg, data.detail || "Erro ao criar produto.", true);
    }
  });
}

// ── Página: item_detail.html ────────────────────────────────────────────────

const btnRegister = document.getElementById("btn-register-mv");
const mvMsg       = document.getElementById("mv-msg");

if (btnRegister && typeof ITEM_ID !== "undefined") {
  btnRegister.addEventListener("click", async () => {
    const movement_type = document.getElementById("mv-type").value;
    const quantity      = parseInt(document.getElementById("mv-qty").value);
    const note          = document.getElementById("mv-note").value;

    if (!quantity || quantity <= 0) {
      msg(mvMsg, "Informe uma quantidade válida.", true); return;
    }

    const { ok, data } = await apiFetch(`/inventory/api/items/${ITEM_ID}/movements/`, {
      method: "POST",
      body: JSON.stringify({ movement_type, quantity, note }),
    });

    if (ok) {
      msg(mvMsg, `Movimentação registrada. Novo saldo: ${data.new_quantity}`);
      // insere nova linha no topo do histórico sem reload
      const tbody = document.getElementById("movements-body");
      const noMv  = document.getElementById("no-movements");
      if (noMv) noMv.remove();

      const badge = movement_type === "ENTRY"
        ? `<span class="badge badge--green">Entrada</span>`
        : `<span class="badge badge--red">Saída</span>`;

      const nowStr = new Date().toLocaleString("pt-BR");
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${badge}</td><td>${quantity}</td><td class="muted">${note || "—"}</td><td class="muted">${nowStr}</td>`;

      if (!tbody) {
        // cria tabela do zero se era empty-state
        const wrap = document.getElementById("movements-wrap");
        wrap.innerHTML = `
          <table class="table">
            <thead><tr><th>Tipo</th><th>Qtd.</th><th>Observação</th><th>Data</th></tr></thead>
            <tbody id="movements-body"></tbody>
          </table>`;
      }
      document.getElementById("movements-body").prepend(tr);

      // atualiza qtd no card de info
      const infoValues = document.querySelectorAll(".info-value");
      if (infoValues.length) infoValues[0].textContent = data.new_quantity;
    } else {
      msg(mvMsg, data.detail || "Erro ao registrar movimentação.", true);
    }
  });
}
