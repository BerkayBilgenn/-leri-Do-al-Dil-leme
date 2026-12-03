/* Aynı dışa aktarılmış TF-IDF sözlüğü ve katsayılar Python ile tarayıcıda kullanılır. */
function predictQuestion(question, model) {
    const rejected = {intent: "kapsam_disi", rejected: true, score: 0, runnerUp: null};
    const text = question.normalize("NFC").replace(/I/g, "ı").replace(/İ/g, "i").toLowerCase();
    const words = (text.match(/[a-zçğıöşü0-9]+/g) || []).map(word => word === "rsı" ? "rsi" : word);
    const ascii = {ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u"};
    const folded = words.join(" ").replace(/[çğıöşü]/g, ch => ascii[ch]);
    if (new RegExp(model.scope_pattern).test(folded)) return {...rejected, reason: "scope"};
    const counts = new Map();
    const add = key => counts.set(key, (counts.get(key) || 0) + 1);
    words.forEach(word => add("w:" + word));
    words.slice(1).forEach((word, i) => add("b:" + words[i] + "|" + word));
    if (model.kind === "hybrid") {
        for (const word of words) {
            const padded = "^" + word + "$";
            for (const width of [3, 4, 5]) {
                for (let i = 0; i + width <= padded.length; i++) add("c:" + padded.slice(i, i+width));
            }
        }
    }
    const blocks = [[], []];
    for (const [feature, count] of counts) {
        if (!Object.hasOwn(model.vocab, feature)) continue;
        const id = model.vocab[feature];
        blocks[Number(feature.startsWith("c:"))].push([id, (1 + Math.log(count)) * model.idf[id]]);
    }
    const active = blocks.filter(block => block.length);
    if (!active.length) return {...rejected, reason: "no_features"};
    const logits = model.bias.slice();
    for (const block of active) {
        const norm = Math.sqrt(block.reduce((s, item) => s + item[1]**2, 0)) * Math.sqrt(active.length);
        for (const [id, value] of block) {
            model.weights[id].forEach((weight, j) => { logits[j] += weight * (value/norm); });
        }
    }
    const peak = Math.max(...logits);
    const exps = logits.map(value => Math.exp(value-peak));
    const total = exps.reduce((a,b) => a+b, 0);
    const ranking = logits.map((_,i) => i).sort((a,b) => logits[b]-logits[a] || a-b);
    const [first, second] = ranking;
    const score = exps[first]/total;
    const runnerUp = model.labels[second];
    if (score < model.threshold) return {...rejected, score, runnerUp, reason: "threshold"};
    const intent = model.labels[first];
    return {intent, score, runnerUp, rejected: intent === "kapsam_disi", reason: "class"};
}
