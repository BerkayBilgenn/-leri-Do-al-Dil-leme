(() => {
  "use strict";

  const {records, metrics, queryModel, qaMetrics, labelNames, evidenceFields, history} =
    JSON.parse(document.getElementById("payload").textContent);
  const $ = id => document.getElementById(id);
  const count = new Intl.NumberFormat("tr-TR");
  const decimal = new Intl.NumberFormat("tr-TR", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const percent = new Intl.NumberFormat("tr-TR", {style: "percent", maximumFractionDigits: 2});
  const dateLong = new Intl.DateTimeFormat("tr-TR", {day: "numeric", month: "long", year: "numeric", timeZone: "UTC"});
  const dateShort = new Intl.DateTimeFormat("tr-TR", {day: "numeric", month: "short", timeZone: "UTC"});
  const isoDate = iso => new Date(iso + "T00:00:00Z");
  const displayDate = (iso, short = false) => (short ? dateShort : dateLong).format(isoDate(iso));
  const pairName = symbol => symbol.endsWith("USDT") ? symbol.slice(0, -4) + " / USDT" : symbol;
  const number = value => Number.isFinite(value) ? decimal.format(value) : "—";
  const rate = value => Number.isFinite(value) ? percent.format(value) : "—";
  const fieldNames = {
    close: "Kapanış", rsi: "RSI (14)", macd: "MACD", signal: "Sinyal",
    histogram: "Histogram", sma20: "SMA (20)", sma50: "SMA (50)"
  };
  const factNames = {
    rsi_zone: "RSI bölgesi", rsi_direction: "RSI değişimi", macd_position: "MACD / sinyal",
    histogram_direction: "Histogram değişimi", ma_relation: "SMA (20) / SMA (50)",
    price_position: "Kapanış / SMA (20)", alignment: "Gösterge uyumu",
    macd_cross: "MACD–sinyal kesişimi", ma_cross: "SMA (20)–SMA (50) kesişimi"
  };
  const presets = {
    kesisim: "Bugün bir kesişim oldu mu?", rsi: "RSI hangi bölgede?", uyum: "MACD ile ortalamalar arasında uyum var mı?"
  };
  const methodNames = {
    keyword: "Anahtar sözcük", word: "Sözcük TF-IDF", hybrid: "Sözcük + karakter TF-IDF",
    minilm: "Çok dilli MiniLM", template: "Sayısal şablon", no_context: "Bağlam cümlesi çıkarılmış", events: "Olay odaklı"
  };
  const seriesStyles = {
    close: {color: "#c6f2a8", line: "solid", dash: []},
    rsi: {color: "#c6f2a8", line: "solid", dash: []},
    macd: {color: "#c6f2a8", line: "solid", dash: []},
    sma20: {color: "#efbd81", line: "dash", dash: [7, 3]},
    sma50: {color: "#b5b9f2", line: "dot", dash: [2, 3]},
    signal: {color: "#efbd81", line: "dash", dash: [7, 3]},
    histogram: {color: "#83bdb9", line: "bar", dash: []}
  };
  const views = {
    price: {label: "Kapanış fiyatı", keys: ["close", "sma20", "sma50"], unit: "USDT"},
    rsi: {label: "RSI (14)", keys: ["rsi"], unit: "puan"},
    macd: {label: "MACD (12, 26, 9)", keys: ["macd", "signal", "histogram"], unit: "USDT"}
  };
  const groups = new Map();
  for (const record of records) {
    if (!groups.has(record.symbol)) groups.set(record.symbol, []);
    groups.get(record.symbol).push(record);
  }
  groups.forEach(rows => rows.sort((a, b) => a.date.localeCompare(b.date)));
  const state = {choices: [], record: null, question: presets.kesisim, intent: null, view: "price", rows: [], point: -1, plot: null};
  const example = groups.get("BTCUSDT")?.find(row => row.date === "2025-01-05" && row.facts.macd_cross === "up" && row.facts.ma_cross === "down");

  function el(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function addRow(body, title, cells) {
    const row = el("tr");
    const head = el("th", title);
    head.scope = "row";
    row.append(head, ...cells.map(value => el("td", value)));
    body.append(row);
    return row;
  }

  function dateHead(id, title, date) {
    const head = $(id);
    head.replaceChildren(document.createTextNode(title), el("small", displayDate(date, true)));
    head.title = displayDate(date);
  }

  function valuesTable(body, fields, exact) {
    const {previous, values} = state.record;
    const fmt = value => exact && Number.isFinite(value) ? String(value).replace(".", ",") : number(value);
    body.replaceChildren();
    fields.forEach(key => addRow(body, fieldNames[key], [fmt(previous[key]), fmt(values[key])]));
  }

  function factText(key, raw) {
    if (key === "alignment") return {aligned: "Aynı yönde", mixed: "Farklı yönlerde", neutral: "Eşitlik var"}[raw];
    if (key === "rsi_zone") return {neutral: "Nötr", oversold: "Aşırı satım", overbought: "Aşırı alım"}[raw];
    if (key === "macd_cross" || key === "ma_cross") return {up: "Yukarı kesişim", down: "Aşağı kesişim", none: "Yeni kesişim yok"}[raw];
    if (key.endsWith("_direction")) return {up: "Arttı", down: "Azaldı", equal: "Değişmedi"}[raw];
    return {up: "Üzerinde", down: "Altında", equal: "Eşit"}[raw];
  }

  function loadChoices(preferredDate) {
    const filter = $("filter").value;
    state.choices = (groups.get($("symbol").value) || []).filter(row => {
      if (filter === "cross") return row.facts.macd_cross !== "none" || row.facts.ma_cross !== "none";
      if (filter === "mixed") return row.facts.alignment === "mixed";
      return true;
    });
    const options = state.choices.map(row => new Option(displayDate(row.date), row.date));
    $("date").replaceChildren(...options);
    if (options.length) {
      const nearby = state.choices.reduce((best, row) => {
        if (!preferredDate) return best;
        return Math.abs(isoDate(row.date) - isoDate(preferredDate)) < Math.abs(isoDate(best.date) - isoDate(preferredDate)) ? row : best;
      }, state.choices[0]);
      $("date").value = nearby.date;
    }
    showRecord();
  }

  function showRecord() {
    const index = state.choices.findIndex(row => row.date === $("date").value);
    const record = state.choices[index];
    state.record = record;
    $("date").disabled = !record;
    $("prev").disabled = index <= 0;
    $("next").disabled = index < 0 || index >= state.choices.length - 1;
    $("recordPanels").hidden = !record;
    $("emptyState").hidden = Boolean(record);
    if (!record) {
      $("recordStatus").textContent = $("emptyState").textContent;
      return;
    }
    const context = pairName(record.symbol) + " · " + displayDate(record.date);
    $("recordStatus").textContent = context + ". Filtrede " + state.choices.length + " kayıt.";
    $("questionContext").textContent = pairName(record.symbol) + " · " + displayDate(record.date, true);
    $("overviewDate").textContent = displayDate(record.date, true);
    $("detailContext").textContent = context + " · UTC";
    $("dailyText").textContent = record.answers.ozet;
    $("eventTags").replaceChildren();
    for (const [key, name] of [["macd_cross", "MACD / sinyal"], ["ma_cross", "SMA (20 / 50)"]]) {
      const dir = record.facts[key];
      if (dir === "none") continue;
      const tag = el("li", name + (dir === "up" ? " ↑ yukarı kesişim" : " ↓ aşağı kesişim"));
      tag.dataset.dir = dir;
      $("eventTags").append(tag);
    }
    for (const name of ["evidence", "values"]) {
      dateHead(name + "Previous", "Önceki gün", record.previous_date);
      dateHead(name + "Today", "Seçili gün", record.date);
    }
    valuesTable($("values"), Object.keys(fieldNames), false);
    $("facts").replaceChildren();
    for (const [key, name] of Object.entries(factNames)) addRow($("facts"), name, [factText(key, record.facts[key]) || "—"]);
    for (const [id, key] of [["templateText", "template"], ["eventsText", "events"], ["noContextText", "no_context"]]) {
      $(id).textContent = record.texts[key];
    }
    showAnswer(false);
    state.rows = (history[record.symbol] || []).filter(row => row.date <= record.date).slice(-60);
    setChartView(state.view);
  }

  function fold(value) {
    return value.toLocaleLowerCase("tr-TR").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i");
  }

  function contextMismatch(question, record) {
    const text = fold(question);
    const selected = fold(record.symbol);
    const aliases = {bitcoin: "btcusdt", btc: "btcusdt", ethereum: "ethusdt", ether: "ethusdt", eth: "ethusdt", solana: "solusdt", sol: "solusdt", dogecoin: "dogeusdt", doge: "dogeusdt", xrp: "xrpusdt", bnb: "bnbusdt", cardano: "adausdt", litecoin: "ltcusdt", avax: "avaxusdt"};
    const named = new Set();
    for (const m of text.matchAll(/\b([a-z][a-z0-9]{1,11})\s*[/_-]\s*(usdt|usdc|usd|try|eur|btc|eth)\b/g)) named.add(m[1] + m[2]);
    for (const m of text.matchAll(/\b([a-z][a-z0-9]{1,10})usdt\b/g)) named.add(m[1] + "usdt");
    for (const m of text.matchAll(/\b(bitcoin|btc|ethereum|ether|eth|solana|sol|dogecoin|doge|xrp|bnb|cardano|litecoin|avax)(?:['’]?(?:nin|nun|in|un|de|da|te|ta|nin|ye|ya))?\b/g)) named.add(aliases[m[1]]);
    if ([...named].some(pair => pair !== selected)) {
      return "Soruda başka bir parite geçiyor. Geçerli kayıt " + pairName(record.symbol) + ". İlgili pariteyi yukarıdan seçip soruyu yeniden gönderin. Veri kümesindeki pariteler " + [...groups.keys()].map(pairName).join(", ") + ".";
    }
    const months = ["ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz", "agustos", "eylul", "ekim", "kasim", "aralik"];
    const dates = [];
    const normalizedDate = (year, month, day) => [year, String(month).padStart(2, "0"), String(day).padStart(2, "0")].join("-");
    for (const m of text.matchAll(/\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b/g)) dates.push(normalizedDate(m[1], m[2], m[3]));
    for (const m of text.matchAll(/\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b/g)) dates.push(normalizedDate(m[3], m[2], m[1]));
    const monthDate = new RegExp("\\b(\\d{1,2})\\s+(" + months.join("|") + ")(?:['’]?(?:ta|te|da|de))?\\b(?:\\s+(\\d{4}))?", "g");
    for (const m of text.matchAll(monthDate)) dates.push(normalizedDate(m[3] || record.date.slice(0, 4), months.indexOf(m[2]) + 1, m[1]));
    if (dates.some(date => date !== record.date)) {
      return "Sorudaki tarih, seçili kayıtla uyuşmuyor. Şu anda " + displayDate(record.date) + " gösteriliyor. Tarih alanından istediğiniz günü seçip soruyu yeniden gönderin.";
    }
    return "";
  }

  function renderEvidence() {
    if (!state.intent) return;
    const fields = evidenceFields[state.intent] || [];
    const exact = $("precision").checked;
    valuesTable($("evidenceRows"), fields, exact);
    const units = fields.includes("rsi") ? (fields.length === 1 ? "RSI boyutsuzdur." : "RSI boyutsuzdur. Diğer değerler USDT cinsindendir.") : "Değerler USDT cinsindendir.";
    $("evidenceNote").textContent = units + (exact ? " Kayda yazılan tam hassasiyet gösteriliyor." : " Değerler iki ondalığa yuvarlanmıştır.");
  }

  function showAnswer(announce) {
    const record = state.record;
    if (!record) return;
    const warning = contextMismatch(state.question, record);
    const prediction = warning ? null : predictQuestion(state.question, queryModel);
    const supported = prediction && !prediction.rejected && Object.hasOwn(record.answers, prediction.intent);
    state.intent = supported ? prediction.intent : null;
    let kind, answer, status;
    if (warning) {
      [kind, answer, status] = ["Kayıt seçimi", warning, "context"];
    } else if (supported) {
      [kind, answer, status] = [labelNames[state.intent], record.answers[state.intent], "supported"];
    } else {
      kind = labelNames.kapsam_disi || "Kapsam dışı";
      status = "unsupported";
      answer = prediction.reason === "scope"
        ? "Bu istek günlük gösterge açıklamasının kapsamı dışında. Seçili günün kapanışı, RSI, MACD, ortalamalar, kesişimler veya gösterge uyumu hakkında sorabilirsiniz."
        : "Bu soruyu seçili günün gösterge verileriyle güvenilir biçimde eşleştiremedim. Bir gösterge adıyla yeniden sorabilir veya örneklerden birini seçebilirsiniz.";
    }
    $("intentLabel").textContent = kind;
    $("intentLabel").closest(".answer").dataset.state = status;
    $("answerText").textContent = answer;
    $("answerText").dataset.intent = state.intent || (warning ? "context" : "kapsam_disi");
    $("answerEvidence").hidden = !supported;
    $("evidenceRows").replaceChildren();
    if (supported) renderEvidence();
    showAskedQuestion();
    if (announce) $("answerStatus").textContent = kind + ". " + answer;
  }

  function showAskedQuestion() {
    const edited = $("question").value.trim() !== state.question;
    $("askedText").hidden = !edited;
    $("askedText").textContent = edited ? "Gösterilen yanıt “" + state.question + "” sorusuna ait." : "";
  }

  function ask(question) {
    const clean = question.trim();
    if (!clean) {
      $("question").setCustomValidity("Yanıtlamak için bir soru yazın.");
      $("question").reportValidity();
      return;
    }
    $("question").setCustomValidity("");
    state.question = clean;
    $("question").value = clean;
    showAnswer(true);
  }

  function setChartView(viewName) {
    state.view = viewName;
    state.point = state.rows.length - 1;
    const view = views[viewName];
    document.querySelectorAll("[data-chart]").forEach(button => button.setAttribute("aria-pressed", String(button.dataset.chart === viewName)));
    const record = state.record;
    const main = view.keys[0];
    const today = record.values[main], previous = record.previous[main];
    $("quoteLabel").textContent = view.label + " · " + displayDate(record.date, true);
    $("quoteValue").textContent = number(today);
    $("quoteUnit").textContent = view.unit;
    let change = "";
    if (Number.isFinite(today) && Number.isFinite(previous)) {
      const diff = today - previous;
      const direction = diff > 0 ? "↑ " : diff < 0 ? "↓ " : "";
      if (viewName === "price" && previous !== 0) {
        const magnitude = Math.abs(diff / previous);
        change = magnitude > 0 && magnitude < .00005 ? "%0,01’den az" : rate(magnitude);
      }
      if (viewName !== "price") {
        change = diff !== 0 && Math.abs(diff) < .005
          ? (viewName === "rsi" ? "0,01 puandan az" : "0,01 USDT’den az")
          : number(Math.abs(diff)) + " " + view.unit;
      }
      if (change) change = "Günlük değişim " + direction + change;
    }
    $("quoteChange").textContent = change;
    const rows = state.rows;
    const canvas = $("chart");
    canvas.dataset.view = viewName;
    canvas.dataset.points = rows.length;
    canvas.dataset.startDate = rows[0]?.date || "";
    canvas.dataset.endDate = rows.at(-1)?.date || "";
    const period = rows.length ? displayDate(rows[0].date) + " – " + displayDate(rows.at(-1).date) : "Geçmiş veri yok";
    $("chartRange").textContent = period + " · " + count.format(rows.length) + " günlük gözlem" + (viewName === "rsi" ? " · Eşikler 30 ve 70" : "");
    canvas.setAttribute("aria-label", [pairName(record.symbol), view.label, period, view.keys.map(key => fieldNames[key]).join(", ")].join(". "));
    updateChartTable();
    showPoint();
    drawChart();
  }

  function updateChartTable() {
    if (!$("chartData").open) return;
    const head = el("tr");
    const keys = views[state.view].keys;
    for (const title of ["Tarih (UTC)", ...keys.map(key => fieldNames[key])]) {
      const th = el("th", title);
      th.scope = "col";
      head.append(th);
    }
    $("chartDataHead").replaceChildren(head);
    $("chartDataBody").replaceChildren();
    for (const row of state.rows.slice().reverse()) addRow($("chartDataBody"), displayDate(row.date), keys.map(key => number(row[key])));
  }

  function showPoint(announce = false) {
    const row = state.rows[state.point];
    $("legend").replaceChildren();
    $("chartPointDate").textContent = row ? displayDate(row.date, true) : "Veri yok";
    if (!row) return;
    const keys = views[state.view].keys;
    for (const key of keys) {
      const item = el("li"), mark = el("span");
      mark.className = "swatch " + seriesStyles[key].line;
      mark.style.setProperty("--series-color", seriesStyles[key].color);
      mark.setAttribute("aria-hidden", "true");
      item.append(mark, document.createTextNode(fieldNames[key] + " " + number(row[key])));
      $("legend").append(item);
    }
    if (announce) $("chartAnnouncer").textContent = displayDate(row.date) + ". " + keys.map(key => fieldNames[key] + " " + number(row[key])).join(". ");
  }

  function drawChart() {
    const canvas = $("chart"), rows = state.rows, view = views[state.view];
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    const scale = Math.min(window.devicePixelRatio || 1, 3);
    if (canvas.width !== Math.round(width * scale) || canvas.height !== Math.round(height * scale)) {
      canvas.width = Math.round(width * scale);
      canvas.height = Math.round(height * scale);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.clearRect(0, 0, width, height);
    if (!rows.length) return;
    const values = rows.flatMap(row => view.keys.map(key => row[key]).filter(Number.isFinite));
    if (!values.length) return;
    let low = Math.min(...values), high = Math.max(...values);
    if (state.view === "rsi") {
      low = 0;
      high = 100;
    } else {
      if (state.view === "macd") { low = Math.min(0, low); high = Math.max(0, high); }
      const pad = (high - low || Math.abs(high) || 1) * .075;
      low -= pad;
      high += pad;
    }
    const ticks = state.view === "rsi" ? [100, 70, 50, 30, 0] : [high, (2 * high + low) / 3, (high + 2 * low) / 3, low];
    const axis = new Intl.NumberFormat("tr-TR", {maximumFractionDigits: high - low < 10 ? 2 : 0});
    ctx.font = "11px -apple-system, BlinkMacSystemFont, Segoe UI, Arial, sans-serif";
    const left = Math.ceil(Math.max(...ticks.map(tick => ctx.measureText(axis.format(tick)).width))) + 9;
    const right = width - 6, top = 13, bottom = height - 24;
    const x = i => rows.length === 1 ? (left + right) / 2 : left + i * (right - left) / (rows.length - 1);
    const y = value => top + (high - value) * (bottom - top) / (high - low);
    state.plot = {left, right};
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    for (const tick of ticks) {
      const threshold = state.view === "rsi" && (tick === 30 || tick === 70);
      ctx.fillStyle = threshold ? "#eac79a" : "#b6cdbc";
      ctx.fillText(axis.format(tick), left - 7, y(tick));
      ctx.strokeStyle = threshold ? "#a99471" : "#385b4f";
      ctx.lineWidth = 1;
      ctx.setLineDash(threshold ? [4, 4] : []);
      ctx.beginPath();
      ctx.moveTo(left, y(tick));
      ctx.lineTo(right, y(tick));
      ctx.stroke();
    }
    ctx.setLineDash([]);
    if (state.view === "macd") {
      const barWidth = Math.max(1, Math.min(8, (right - left) / rows.length * .68));
      ctx.fillStyle = seriesStyles.histogram.color;
      for (const [i, row] of rows.entries()) {
        if (!Number.isFinite(row.histogram)) continue;
        const edge = y(row.histogram), zero = y(0);
        ctx.fillRect(x(i) - barWidth / 2, Math.min(zero, edge), barWidth, Math.max(.7, Math.abs(zero - edge)));
      }
      ctx.strokeStyle = "#96ada2";
      ctx.beginPath();
      ctx.moveTo(left, y(0));
      ctx.lineTo(right, y(0));
      ctx.stroke();
    }
    for (const key of view.keys.filter(key => key !== "histogram")) {
      const style = seriesStyles[key];
      ctx.beginPath();
      ctx.strokeStyle = style.color;
      ctx.lineWidth = key === view.keys[0] ? 2.1 : 1.65;
      ctx.setLineDash(style.dash);
      let connected = false;
      rows.forEach((row, i) => {
        if (!Number.isFinite(row[key])) { connected = false; return; }
        if (connected) ctx.lineTo(x(i), y(row[key]));
        else ctx.moveTo(x(i), y(row[key]));
        connected = true;
      });
      ctx.stroke();
    }
    ctx.setLineDash([]);
    const point = rows[state.point];
    if (point) {
      ctx.strokeStyle = "#9bb3a2";
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 4]);
      ctx.beginPath();
      ctx.moveTo(x(state.point), top);
      ctx.lineTo(x(state.point), bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      const primary = view.keys[0];
      if (Number.isFinite(point[primary])) {
        ctx.beginPath();
        ctx.arc(x(state.point), y(point[primary]), 3, 0, Math.PI * 2);
        ctx.fillStyle = seriesStyles[primary].color;
        ctx.fill();
      }
    }
    ctx.fillStyle = "#b6cdbc";
    ctx.textBaseline = "bottom";
    ctx.textAlign = "left";
    ctx.fillText(displayDate(rows[0].date, true), left, height - 2);
    if (rows.length > 1) {
      ctx.textAlign = "right";
      ctx.fillText(displayDate(rows.at(-1).date, true), right, height - 2);
    }
  }

  function selectPoint(index, announce = false) {
    const next = Math.max(0, Math.min(state.rows.length - 1, index));
    if (next === state.point) return;
    state.point = next;
    showPoint(announce);
    drawChart();
  }

  function pointAt(event) {
    const {plot, rows} = state;
    if (!plot || !rows.length) return;
    const offset = event.clientX - $("chart").getBoundingClientRect().left;
    selectPoint(Math.round((offset - plot.left) / (plot.right - plot.left) * (rows.length - 1)));
  }

  function showExperiments() {
    const data = metrics.dataset;
    $("total").textContent = count.format(data.evaluation_rows);
    $("symbolCount").textContent = count.format(groups.size);
    $("crossCount").textContent = count.format(Object.values(data.by_symbol).reduce((n, row) => n + (row.macd_cross || 0) + (row.ma_cross || 0), 0));
    $("datasetPeriod").textContent = "Binance Spot · " + displayDate(data.period[0], true) + " – " + displayDate(data.period[1]) + " · UTC";
    const deployed = qaMetrics.deployed;
    for (const key of ["keyword", "word", "hybrid", "minilm"]) {
      const m = qaMetrics.methods[key];
      if (!m) continue;
      const row = addRow($("qaMethods"), methodNames[key], [rate(m.accuracy), rate(m.macro_f1), rate(m.noisy_macro_f1)]);
      if (key === deployed) {
        row.dataset.deployed = "true";
        row.firstChild.append(el("small", "Demoda kullanılıyor"));
      }
    }
    const {train, dev, test} = qaMetrics.splits;
    $("splitNote").textContent = "Eğitimde " + train + ", geliştirmede " + dev + ", testte " + test + " soru kullanıldı. Aynı ifade ailesindeki sorular tek bölümde tutuldu.";
    const selected = qaMetrics.methods[deployed];
    $("matrixNote").textContent = methodNames[deployed] + " · Satırlar gerçek sınıfı, sütunlar tahmini gösterir. Hücrelerdeki değerler soru sayılarıdır.";
    const labels = qaMetrics.labels;
    const columnLabels = {kapanis: "Kapanış", rsi: "RSI", macd: "MACD", ortalama: "Ort.", kesisim: "Kes.", uyum: "Uyum", ozet: "Özet", kapsam_disi: "Dışı"};
    const header = el("tr");
    for (const id of [null, ...labels]) {
      const cell = el("th", id ? columnLabels[id] || labelNames[id] : "Gerçek / Tahmin");
      cell.scope = "col";
      if (id) cell.title = labelNames[id];
      header.append(cell);
    }
    $("matrixHead").append(header);
    labels.forEach((id, i) => {
      const counts = selected.confusion[i];
      const row = addRow($("matrixBody"), labelNames[id], counts);
      counts.forEach((n, j) => {
        const cell = row.cells[j + 1];
        if (i === j) cell.className = "diagonal";
        else if (n) cell.className = "error-cell";
        cell.title = labelNames[id] + " → " + labelNames[labels[j]] + " · " + n;
      });
    });
    const errors = qaMetrics.examples || [];
    if (errors.length) {
      const list = el("ul");
      $("errorExamples").append(el("h4", "Testten " + Math.min(4, errors.length) + " hata örneği"), list);
      for (const error of errors.slice(0, 4)) {
        const item = el("li", "“" + error.question + "”");
        item.append(el("small", "Gerçek sınıf “" + labelNames[error.gold] + "” · Tahmin “" + labelNames[error.predicted] + "”"));
        list.append(item);
      }
    } else if (selected.n === selected.correct && selected.n > 0) {
      $("errorExamples").append(el("p", "Bu test bölümünde bütün sorular doğru sınıflandırıldı."));
    }
    for (const key of ["template", "no_context", "events"]) {
      const m = metrics.methods[key];
      addRow($("metrics"), methodNames[key], [rate(m.numeric_precision), rate(m.state_recall), rate(m.event_recall), rate(m.complete_rate)]);
    }
    const m = metrics.methods.events;
    $("generationNote").textContent = "Olay odaklı anlatımda " + count.format(m.numeric_correct) + " sayısal alan ve " + count.format(m.event_tp) + " gerçekleşmiş kesişim doğru aktarıldı.";
    const allDates = Object.values(history).flatMap(rows => rows.length ? [rows[0].date, rows.at(-1).date] : []).sort();
    const range = allDates.length ? displayDate(allDates[0]) + " – " + displayDate(allDates.at(-1)) + ". " : "";
    $("sourceNote").textContent = range + "Binance Spot günlük mumlarından " + count.format(data.total_rows) + " kayıt alındı. " + count.format(data.warmup_rows) + " kayıt gösterge hesabının ısınma dönemine ayrıldı. Gün sınırı UTC’dir.";
    $("sourceHash").textContent = data.prices_sha256;
    $("languageNote").textContent = "Türkçe sorunun konusunu yerel sınıflandırıcı belirler. Demoda " + methodNames[deployed] + " ile eğitilmiş doğrusal model kullanılır. Yanıtlar seçili kaydın göstergelerinden ve tanımlı olay kurallarından üretilir." +
      (qaMetrics.methods.minilm ? " MiniLM karşılaştırmasında önceden hesaplanan soru vektörleri sınıf merkezlerine yakınlıkla etiketlenir." : "");
  }

  $("symbol").replaceChildren(...[...groups.keys()].map(symbol => new Option(pairName(symbol), symbol)));
  $("caseButton").hidden = !example;
  $("caseButton").addEventListener("click", () => {
    $("symbol").value = example.symbol;
    $("filter").value = "all";
    $("question").value = state.question = presets.kesisim;
    state.view = "price";
    loadChoices(example.date);
  });
  $("symbol").addEventListener("change", () => loadChoices($("date").value));
  $("filter").addEventListener("change", () => loadChoices($("date").value));
  $("date").addEventListener("change", showRecord);
  for (const [id, step] of [["prev", -1], ["next", 1]]) {
    $(id).addEventListener("click", () => {
      $("date").selectedIndex += step;
      showRecord();
    });
  }
  $("questionForm").addEventListener("submit", event => { event.preventDefault(); ask($("question").value); });
  $("question").addEventListener("input", () => { $("question").setCustomValidity(""); showAskedQuestion(); });
  document.querySelectorAll("[data-preset]").forEach(button => button.addEventListener("click", () => ask(presets[button.dataset.preset])));
  $("precision").addEventListener("change", renderEvidence);
  document.querySelectorAll("[data-chart]").forEach(button => button.addEventListener("click", () => setChartView(button.dataset.chart)));
  $("chartData").addEventListener("toggle", updateChartTable);
  $("chart").addEventListener("pointermove", event => { if (event.pointerType !== "touch") pointAt(event); });
  $("chart").addEventListener("pointerdown", pointAt);
  $("chart").addEventListener("pointerleave", event => { if (event.pointerType !== "touch") selectPoint(state.rows.length - 1); });
  $("chart").addEventListener("blur", () => selectPoint(state.rows.length - 1));
  $("chart").addEventListener("keydown", event => {
    const keys = {ArrowLeft: state.point - 1, ArrowRight: state.point + 1, Home: 0, End: state.rows.length - 1, Escape: state.rows.length - 1};
    if (!Object.hasOwn(keys, event.key)) return;
    event.preventDefault();
    selectPoint(keys[event.key], true);
  });
  $("download").addEventListener("click", () => {
    const record = state.record;
    const url = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], {type: "application/json;charset=utf-8"}));
    const link = el("a");
    link.href = url;
    link.download = record.symbol + "-" + record.date + ".json";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  if ("ResizeObserver" in window) new ResizeObserver(drawChart).observe($("chart"));
  else window.addEventListener("resize", drawChart);
  showExperiments();
  $("question").value = state.question;
  if (example) $("symbol").value = example.symbol;
  loadChoices(example?.date);
})();
