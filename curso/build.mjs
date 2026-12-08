// build.mjs: gera dist/ a partir de conteudo/*.md, app/* e do código de ../projeto-atlas.
// Uso: node build.mjs        (sem dependências externas)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const CONTEUDO = path.join(AQUI, 'conteudo');
const APP = path.join(AQUI, 'app');
const DIST = path.join(AQUI, 'dist');
const PROJETO = path.resolve(AQUI, '..', 'projeto-atlas');
const WIDGETS = new Set(['loop-agente', 'tokenizador', 'custo', 'autonomia', 'padroes', 'janela-contexto',
  'prefill-decode', 'latencia', 'eval-lab', 'passk', 'trifecta', 'projeto']);
const NOTAS = { conceito: 'Conceito', dica: 'Dica', atencao: 'Atenção', analogia: 'Analogia',
  pratica: 'Mão na massa', fonte: 'Fonte', nota2026: 'Estado da arte · dez/2026', biblioteca: 'Biblioteca' };
// Rótulos aceitos dentro de :::funcao (cada um abre um campo da ficha)
const CAMPOS_FICHA = ['Para que serve', 'Recebe', 'Devolve', 'Campos', 'Métodos', 'Usa', 'Levanta', 'Efeitos', 'Cuidado', 'Exemplo', 'Onde aparece'];
const erros = [];
const linksInternos = [];   // [texto](#m05-l04): conferidos no fim do build
const avisos = [];

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const slug = (s) => s.replace(/@/g, ' at ').replace(/\^/g, ' hat ').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

// ---------------------------------------------------------------- realce de sintaxe
const R = (re, cls) => [new RegExp(re.source, 'y' + (re.flags.includes('i') ? 'i' : '')), cls];
const STR = /(?:[rRbBfFuU]{0,2})("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')/;
const REGRAS = {
  python: [R(/#[^\n]*/, 'com'), R(STR, 'str'), R(/@[\w.]+/, 'deco'),
    R(/(?<=\b(?:def|class)\s+)[A-Za-z_]\w*/, 'fn'),
    R(/\b(?:def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|import|from|as|with|try|except|finally|raise|lambda|yield|async|await|pass|break|continue|global|nonlocal|assert|del)\b/, 'kw'),
    R(/\b(?:print|len|range|str|int|float|bool|dict|list|set|tuple|isinstance|getattr|super|open|enumerate|zip|map|sorted|sum|min|max|any|all|type|round|self|cls)\b/, 'bi'),
    R(/\b\d[\d_]*(?:\.\d+)?(?:e[+-]?\d+)?\b/, 'num'), R(/\b[A-Za-z_]\w*(?=\()/, 'fn'), R(/\b[A-Za-z_]\w*\b/, '')],
  bash: [R(/(?<=^|\s)#[^\n]*/, 'com'), R(/"(?:\\.|[^"\\])*"|'[^']*'/, 'str'), R(/\$\{?\w+\}?/, 'attr'),
    R(/(?<=^|\n|&&\s|\|\s)\s*(?:uv|pip|python|python3|docker|git|curl|make|npm|node|claude|cd|cp|mkdir|echo|cat|export|source|uvicorn|pytest|ollama|vllm|sudo|brew|winget)\b/, 'fn'),
    R(/(?<=\s)--?[\w-]+/, 'attr'), R(/\b[\w./-]+\b/, '')],
  json: [R(/"(?:\\.|[^"\\])*"(?=\s*:)/, 'attr'), R(/"(?:\\.|[^"\\])*"/, 'str'), R(/\b(?:true|false|null)\b/, 'kw'), R(/-?\b\d+(?:\.\d+)?\b/, 'num')],
  toml: [R(/#[^\n]*/, 'com'), R(/(?<=^|\n)\[[^\]\n]+\]/, 'kw'), R(/(?<=^|\n)[\w.-]+(?=\s*=)/, 'attr'), R(/"(?:\\.|[^"\\])*"|'[^']*'/, 'str'),
    R(/\b(?:true|false)\b/, 'kw'), R(/\b\d+(?:\.\d+)?\b/, 'num')],
  yaml: [R(/#[^\n]*/, 'com'), R(/(?<=^|\n)\s*-?\s*[\w.-]+(?=:)/, 'attr'), R(/"(?:\\.|[^"\\])*"|'[^']*'/, 'str'),
    R(/\b(?:true|false|null)\b/, 'kw'), R(/\b\d+(?:\.\d+)?\b/, 'num')],
  dockerfile: [R(/#[^\n]*/, 'com'), R(/(?<=^|\n)(?:FROM|RUN|COPY|WORKDIR|ENV|EXPOSE|CMD|USER|HEALTHCHECK|ARG|ENTRYPOINT|ADD|LABEL)\b/, 'kw'),
    R(/"(?:\\.|[^"\\])*"/, 'str')],
  prompt: [R(/<!--[\s\S]*?-->/, 'com'), R(/<\/?[\w-]+(?:\s[^>\n]*)?>/, 'kw'), R(/\{[\w_]+\}/, 'attr')],
};
REGRAS.ini = REGRAS.toml;
const NOMES_LING = { python: 'Python', bash: 'Terminal', json: 'JSON', toml: 'TOML', yaml: 'YAML', dockerfile: 'Dockerfile',
  prompt: 'Prompt', texto: 'Texto', ini: 'Config', http: 'HTTP' };

function realce(src, lang) {
  const regras = REGRAS[lang];
  if (!regras) return esc(src);
  let out = '';
  let pos = 0;
  let plano = '';
  while (pos < src.length) {
    let casou = false;
    for (const [re, cls] of regras) {
      re.lastIndex = pos;
      const m = re.exec(src);
      if (m && m[0].length) {
        if (plano) { out += esc(plano); plano = ''; }
        out += cls ? `<span class="t-${cls}">${esc(m[0])}</span>` : esc(m[0]);
        pos += m[0].length;
        casou = true;
        break;
      }
    }
    if (!casou) plano += src[pos++];
  }
  return out + esc(plano);
}

function blocoCodigo(src, lang, titulo, extra = '') {
  const l = lang in REGRAS || lang in NOMES_LING ? lang : 'texto';
  const rot = titulo ? `<span class="cod-arq">${esc(titulo)}</span>` : `<span class="cod-ling">${NOMES_LING[l] || l}</span>`;
  return `<figure class="codigo"><figcaption>${rot}${extra}<button type="button" class="copiar">Copiar</button></figcaption>` +
    `<pre><code class="ling-${l}">${realce(src.replace(/\s+$/, ''), l)}</code></pre></figure>`;
}

// ---------------------------------------------------------------- arquivos do projeto
const LING_EXT = { '.py': 'python', '.toml': 'toml', '.md': 'prompt', '.json': 'json', '.jsonl': 'json', '.yml': 'yaml',
  '.yaml': 'yaml', '.sh': 'bash', '.example': 'bash', '.csv': 'texto', '.txt': 'texto' };
const lingDe = (p) => {
  const base = path.basename(p);
  if (base === 'Dockerfile') return 'dockerfile';
  if (base === 'Makefile' || base.startsWith('.')) return base === '.env.example' ? 'bash' : (base === 'Makefile' ? 'bash' : 'texto');
  if (base === 'README.md' || base === 'AGENTS.md') return 'texto';
  return LING_EXT[path.extname(p)] || 'texto';
};

function extrairSimbolo(src, simbolo) {
  const linhas = src.split('\n');
  let ini = 0;
  let fim = linhas.length;
  let indent = -1;
  for (const nome of simbolo.split('.')) {
    const re = new RegExp(`^(\\s*)(?:async\\s+)?(?:def|class)\\s+${nome}\\b`);
    let achou = -1;
    for (let k = ini; k < fim; k++) {
      const m = linhas[k].match(re);
      if (m && m[1].length > indent) { achou = k; indent = m[1].length; break; }
    }
    if (achou < 0) return null;
    let f = achou + 1;
    while (f < fim) {
      const x = linhas[f];
      if (x.trim() && x.match(/^\s*/)[0].length <= indent && !/^\s*[)\]}]/.test(x)) break;
      f++;
    }
    ini = achou;
    fim = f;
  }
  let s = ini;
  while (s > 0 && /^\s*@/.test(linhas[s - 1])) s--;
  let e = fim;
  while (e > s && !linhas[e - 1].trim()) e--;
  const ded = linhas[s].match(/^\s*/)[0].length;
  const texto = linhas.slice(s, e).map((x) => x.slice(Math.min(ded, x.match(/^\s*/)[0].length))).join('\n');
  return { texto, ini: s + 1, fim: e };
}

function blocoArquivo(spec, ctx) {
  const m = spec.match(/^([^#:]+)(?:#([\w.]+)|:(\d+)-(\d+))?$/);
  const rel = m ? m[1] : spec;
  const abs = path.join(PROJETO, rel);
  if (!m || !fs.existsSync(abs)) { erros.push(`${ctx.onde}: ::arquivo não encontrado "${spec}"`); return ''; }
  const src = fs.readFileSync(abs, 'utf8');
  let texto = src;
  let det = '';
  if (m[2]) {
    const r = extrairSimbolo(src, m[2]);
    if (!r) { erros.push(`${ctx.onde}: símbolo "${m[2]}" não encontrado em ${rel}`); return ''; }
    texto = r.texto;
    det = ` · ${m[2]} · linhas ${r.ini}–${r.fim}`;
  } else if (m[3]) {
    texto = src.split('\n').slice(+m[3] - 1, +m[4]).join('\n');
    det = ` · linhas ${m[3]}–${m[4]}`;
  }
  const extra = `<a class="cod-ver" href="#projeto" data-arq="${esc(rel)}">ver no projeto</a>`;
  return blocoCodigo(texto, lingDe(rel), rel + det, extra);
}

const brutos = {};
function lerProjeto() {
  const PULAR = new Set(['.pytest_cache', '__pycache__', '.venv', 'sandbox', 'traces', 'saidas', 'resultados', '.git', '.ruff_cache',
    'mlruns', 'mlartifacts', 'chroma', 'uv.lock', 'mlflow.db', 'estado.db', 'drift.html']);
  const arquivos = [];
  const andar = (dir) => {
    for (const nome of fs.readdirSync(dir).sort()) {
      const abs = path.join(dir, nome);
      const rel = path.relative(PROJETO, abs).split(path.sep).join('/');
      if (PULAR.has(nome) || nome.endsWith('.egg-info') || nome === '.env' || nome === '.DS_Store' || nome === 'memoria.json') continue;
      if (fs.statSync(abs).isDirectory()) { andar(abs); continue; }
      let txt = fs.readFileSync(abs, 'utf8');
      brutos[rel] = txt;
      if (nome.endsWith('.ipynb')) continue;   // cadernos aparecem no Laboratório, não na página Projeto
      const total = txt.split('\n').length;
      if (nome.endsWith('.csv')) txt = txt.split('\n').slice(0, 25).join('\n') + `\n… (${(total - 2).toLocaleString('pt-BR')} linhas de dados no arquivo completo)`;
      arquivos.push({ caminho: rel, linhas: total, html: realce(txt.replace(/\s+$/, ''), lingDe(rel)) });
    }
  };
  andar(PROJETO);
  return arquivos;
}

// ---------------------------------------------------------------- glossário
function lerGlossario() {
  // glossario.md + glossario-*.md (cada autor pode acrescentar termos no próprio arquivo)
  const txt = fs.readdirSync(CONTEUDO).filter((f) => /^glossario.*\.md$/.test(f)).sort()
    .map((f) => fs.readFileSync(path.join(CONTEUDO, f), 'utf8')).join('\n');
  const entradas = [];
  let atual = null;
  for (const linha of txt.split('\n')) {
    if (linha.startsWith('## ')) { atual = { termo: linha.slice(3).trim(), sinonimos: [], def: [] }; entradas.push(atual); continue; }
    if (!atual) continue;
    const m = linha.match(/^sinonimos:\s*(.*)$/i);
    if (m) { atual.sinonimos = m[1].split(',').map((s) => s.trim()).filter(Boolean); continue; }
    atual.def.push(linha);
  }
  const mapa = new Map();
  for (const e of entradas) {
    e.id = slug(e.termo);
    for (const n of [e.termo, ...e.sinonimos]) {
      const k = slug(n);
      if (mapa.has(k) && mapa.get(k) !== e) erros.push(`glossário: "${n}" aparece em dois termos`);
      mapa.set(k, e);
    }
  }
  entradas.sort((a, b) => a.termo.localeCompare(b.termo, 'pt-BR'));
  return { entradas, mapa };
}
const G = lerGlossario();

// ---------------------------------------------------------------- markdown
function inline(txt, ctx) {
  const guarda = [];
  const prot = (html) => `\u0000${guarda.push(html) - 1}\u0000`;
  txt = txt.replace(/`([^`]+)`/g, (_, c) => prot(`<code>${esc(c)}</code>`));
  txt = txt.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_, t, rotulo) => {
    const e = G.mapa.get(slug(t));
    const texto = rotulo ?? t;
    if (!e) { erros.push(`${ctx.onde}: termo de glossário desconhecido "${t}"`); return prot(esc(texto)); }
    if (ctx.semTermos) return prot(esc(texto));
    ctx.termos?.add(e.id);
    return prot(`<button type="button" class="termo" data-t="${e.id}">${esc(texto)}</button>`);
  });
  txt = txt.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, t, u) => {
    const ext = /^https?:/.test(u);
    if (u.startsWith('#')) linksInternos.push({ alvo: u.slice(1), onde: ctx.onde });
    return prot(`<a href="${esc(u)}"${ext ? ' target="_blank" rel="noopener"' : ''}>${inline(t, { ...ctx, semTermos: true })}</a>`);
  });
  txt = esc(txt)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*\w])\*(?!\s)([^*\n]+?)\*(?!\w)/g, '$1<em>$2</em>');
  return txt.replace(/\u0000(\d+)\u0000/g, (_, i) => guarda[+i]);
}

const ESPECIAL = /^(```|:::|::\w|#{2,3}\s|\||>\s?|\s*(?:[-*]|\d+\.)\s)/;

function blocos(linhas, ctx) {
  const out = [];
  let i = 0;
  while (i < linhas.length) {
    const l = linhas[i];
    let m;
    if (!l.trim()) { i++; continue; }
    if ((m = l.match(/^\s*```(\w*)\s*(.*)$/))) {
      const titulo = (m[2].match(/title="([^"]+)"/) || [])[1];
      const corpo = [];
      const recuo = l.match(/^\s*/)[0].length;
      i++;
      while (i < linhas.length && !/^\s*```\s*$/.test(linhas[i])) corpo.push(linhas[i++].slice(recuo));
      i++;
      out.push(blocoCodigo(corpo.join('\n'), m[1] || 'texto', titulo));
      continue;
    }
    if ((m = l.match(/^:::(\w+)\s*(.*)$/))) {
      const corpo = [];
      let prof = 1;
      let emCodigo = false;
      i++;
      while (i < linhas.length) {
        const x = linhas[i];
        if (/^\s*```/.test(x)) emCodigo = !emCodigo;
        if (!emCodigo) {
          if (/^:::\w/.test(x)) prof++;
          else if (/^:::\s*$/.test(x) && --prof === 0) break;
        }
        corpo.push(x);
        i++;
      }
      if (prof !== 0) erros.push(`${ctx.onde}: bloco :::${m[1]} sem ::: de fechamento`);
      i++;
      out.push(especial(m[1], m[2].trim(), corpo, ctx));
      continue;
    }
    if ((m = l.match(/^::widget\s+([\w-]+)\s*(.*)$/))) {
      if (!WIDGETS.has(m[1])) erros.push(`${ctx.onde}: widget desconhecido "${m[1]}"`);
      out.push(`<div class="widget" data-widget="${m[1]}" data-arg="${esc(m[2])}"><p class="w-carrega">Carregando o interativo…</p></div>`);
      i++;
      continue;
    }
    if ((m = l.match(/^::arquivo\s+(\S+)/))) { out.push(blocoArquivo(m[1], ctx)); i++; continue; }
    if ((m = l.match(/^::caderno\s+(\S+)/))) { out.push(blocoCaderno(m[1], ctx)); i++; continue; }
    if ((m = l.match(/^(#{2,3})\s+(.*)$/))) {
      const n = m[1].length;
      out.push(`<h${n}>${inline(m[2], ctx)}</h${n}>`);
      i++;
      continue;
    }
    if (l.startsWith('|')) {
      const rows = [];
      while (i < linhas.length && linhas[i].startsWith('|')) rows.push(linhas[i++]);
      out.push(tabela(rows, ctx));
      continue;
    }
    if (/^>\s?/.test(l)) {
      const corpo = [];
      while (i < linhas.length && /^>\s?/.test(linhas[i])) corpo.push(linhas[i++].replace(/^>\s?/, ''));
      out.push(`<blockquote>${blocos(corpo, ctx)}</blockquote>`);
      continue;
    }
    if (/^\s*(?:[-*]|\d+\.)\s/.test(l)) {
      const corpo = [];
      while (i < linhas.length) {
        const x = linhas[i];
        const item = /^\s*(?:[-*]|\d+\.)\s/.test(x);
        const cont = /^\s{2,}\S/.test(x);
        const prox = linhas[i + 1] ?? '';
        if (item || cont) { corpo.push(x); i++; continue; }
        if (!x.trim() && (/^\s*(?:[-*]|\d+\.)\s/.test(prox) || /^\s{2,}\S/.test(prox))) { corpo.push(x); i++; continue; }
        break;
      }
      out.push(lista(corpo, ctx));
      continue;
    }
    const par = [];
    while (i < linhas.length && linhas[i].trim() && !(par.length && ESPECIAL.test(linhas[i]))) par.push(linhas[i++].trim());
    out.push(`<p>${inline(par.join(' '), ctx)}</p>`);
  }
  return out.join('\n');
}

function lista(linhas, ctx) {
  const ordenada = /^\s*\d+\./.test(linhas[0]);
  const base = linhas[0].match(/^\s*/)[0].length;
  const itens = [];
  for (const x of linhas) {
    const m = x.match(/^(\s*)(?:[-*]|\d+\.)\s+(.*)$/);
    if (m && m[1].length <= base + 1) { itens.push({ texto: m[2], sub: [] }); continue; }
    if (!itens.length) continue;
    const it = itens.at(-1);
    if (m || it.sub.length || /^\s*```/.test(x)) it.sub.push(x.slice(Math.min(base + 2, x.match(/^\s*/)[0].length)));
    else if (x.trim()) it.texto += ' ' + x.trim();
  }
  const tag = ordenada ? 'ol' : 'ul';
  return `<${tag}>${itens.map((it) => `<li>${inline(it.texto, ctx)}${it.sub.length ? blocos(it.sub, ctx) : ''}</li>`).join('')}</${tag}>`;
}

// divide por | fora de [[termo|texto]], `código` e \|
function dividirBarras(t) {
  const out = [];
  let cur = '';
  let colch = 0;
  let cod = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (c === '\\' && t[i + 1] === '|') { cur += '\\|'; i++; continue; }
    if (c === '`') cod = !cod;
    else if (!cod && c === '[' && t[i + 1] === '[') { colch++; cur += '[['; i++; continue; }
    else if (!cod && c === ']' && t[i + 1] === ']' && colch) { colch--; cur += ']]'; i++; continue; }
    else if (c === '|' && !cod && !colch) { out.push(cur); cur = ''; continue; }
    cur += c;
  }
  out.push(cur);
  return out;
}

function tabela(rows, ctx) {
  const cel = (r) => dividirBarras(r.trim().replace(/^\||\|$/g, '')).map((c) => c.trim().replace(/\\\|/g, '|'));
  const cab = cel(rows[0]);
  const temSep = rows[1] && /^\|?\s*:?-{2,}/.test(rows[1]);
  const corpo = rows.slice(temSep ? 2 : 1).map(cel);
  const alinh = temSep ? cel(rows[1]).map((c) => (c.endsWith(':') ? ' class="num"' : '')) : [];
  const longa = cab.length >= 3 && corpo.some((r) => r.some((c) => c.length > 38));
  const ths = cab.map((c, k) => `<th${alinh[k] || ''}>${inline(c, ctx)}</th>`).join('');
  const trs = corpo.map((r) => `<tr>${r.map((c, k) => `<td${alinh[k] || ''} data-l="${esc(cab[k] || '').replace(/[*`]/g, '')}">${inline(c, ctx)}</td>`).join('')}</tr>`).join('');
  return `<div class="scroll tabela"><table${longa ? ' class="stack"' : ''}><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table></div>`;
}

function arvore(corpo) {
  const nos = corpo.filter((l) => l.trim()).map((l) => {
    const prof = Math.floor(l.match(/^\s*/)[0].length / 2);
    const [, nome, com] = l.trim().match(/^(.*?)(?:\s+#\s*(.*))?$/);
    return { prof, nome, com };
  });
  const linhas = nos.map((n, k) => {
    let pre = '';
    for (let d = 1; d <= n.prof; d++) {
      let ultimo = true;
      for (let j = k + 1; j < nos.length; j++) {
        if (nos[j].prof < d) break;
        if (nos[j].prof === d) { ultimo = false; break; }
      }
      if (d === n.prof) pre += ultimo ? '└── ' : '├── ';
      else {
        let anc = true;
        const anc_k = (() => { for (let j = k - 1; j >= 0; j--) if (nos[j].prof === d) return j; return -1; })();
        if (anc_k >= 0) for (let j = anc_k + 1; j < nos.length; j++) { if (nos[j].prof < d) break; if (nos[j].prof === d) { anc = false; break; } }
        pre += anc ? '    ' : '│   ';
      }
    }
    const cls = n.nome.endsWith('/') ? 'pasta' : 'arq';
    return `<span class="ramo">${pre}</span><span class="${cls}">${esc(n.nome)}</span>${n.com ? `<span class="t-com">  # ${esc(n.com)}</span>` : ''}`;
  });
  return `<figure class="arvore"><pre>${linhas.join('\n')}</pre></figure>`;
}

function quiz(corpo, ctx) {
  const qs = [];
  for (const l of corpo) {
    const t = l.trim();
    if (!t) continue;
    if (t.startsWith('? ')) qs.push({ q: t.slice(2), ops: [], exp: [] });
    else if (!qs.length) erros.push(`${ctx.onde}: quiz começa sem "? pergunta"`);
    else if (/^[-+] /.test(t)) qs.at(-1).ops.push({ txt: t.slice(2), certa: t[0] === '+' });
    else if (t.startsWith('>')) qs.at(-1).exp.push(t.replace(/^>\s?/, ''));
    else qs.at(-1).ops.length ? qs.at(-1).exp.push(t) : (qs.at(-1).q += ' ' + t);
  }
  ctx.quizzes = (ctx.quizzes || 0) + qs.length;
  return `<section class="quiz" aria-label="Teste rápido"><h3 class="quiz-tit">Teste rápido</h3>${qs.map((q, n) => {
    const certas = q.ops.filter((o) => o.certa).length;
    if (certas !== 1 || q.ops.length < 2) erros.push(`${ctx.onde}: pergunta "${q.q.slice(0, 40)}" precisa de 1 certa e 2+ alternativas`);
    return `<div class="q" data-id="${ctx.idLicao}-q${n + 1}"><p class="q-txt">${inline(q.q, ctx)}</p><div class="ops">${q.ops.map((o) =>
      `<button type="button" class="op" data-c="${o.certa ? 1 : 0}">${inline(o.txt, ctx)}</button>`).join('')}</div>` +
      `<div class="q-exp" hidden>${q.exp.length ? blocos(q.exp, ctx) : ''}</div></div>`;
  }).join('')}</section>`;
}

function especial(tipo, arg, corpo, ctx) {
  if (tipo in NOTAS) {
    return `<aside class="nota n-${tipo}"><p class="nota-tit"><span class="ico" aria-hidden="true"></span>${inline(arg || NOTAS[tipo], ctx)}</p>${blocos(corpo, ctx)}</aside>`;
  }
  if (tipo === 'quiz') return quiz(corpo, ctx);
  if (tipo === 'funcao') return ficha(arg, corpo, ctx);
  if (tipo === 'exercicio') return exercicio(arg, corpo, ctx);
  if (tipo === 'tree') return arvore(corpo);
  if (tipo === 'flow') {
    // Cada estação pode ter a própria cor: "Linha Azul {azul} | ...". Sem {cor}, o trilho usa a cor do módulo.
    const CORES = new Set(['azul', 'verm', 'amar', 'verde', 'cinza', 'roxo', 'laranja']);
    const itens = corpo.filter((l) => l.trim()).map((l) => {
      const [n, ...d] = dividirBarras(l);
      const m = n.trim().match(/^(.*?)\s*\{(\w+)\}$/);
      if (m && !CORES.has(m[2])) erros.push(`${ctx.onde}: cor desconhecida "{${m[2]}}" no flow (use ${[...CORES].join(', ')})`);
      return [m ? m[1] : n.trim(), d.join('|').trim(), m ? m[2] : null];
    });
    const cores = itens.some(([, , c]) => c);
    const loop = /^loop\b/.test(arg || '');
    // Vertical quando a linha horizontal ficaria apertada: muitas estações, textos longos ou palavras compridas.
    const maxDesc = Math.max(...itens.map(([, d]) => d.replace(/`|\[\[|\]\]/g, '').length));
    const maxPalavra = Math.max(...itens.flatMap(([n, d]) => (n + ' ' + d).replace(/`/g, '').split(/\s+/).map((p) => p.length)));
    const vert = itens.length >= 6 || (itens.length === 5 && maxDesc > 48) || (itens.length === 4 && maxDesc > 72) || maxPalavra > 18;
    const leg = loop ? (arg.slice(4).trim() || 'repete até o modelo responder sem pedir ferramenta') : '';
    return `<figure class="flow${loop ? ' loop' : ''}${cores ? ' cores' : ''}${vert ? ' vert' : ''}" style="--n:${itens.length}"><ol>${itens.map(([n, d, c]) =>
      `<li${c ? ` style="--k:var(--${c})"` : ''}><span class="est" aria-hidden="true"></span><b>${inline(n, ctx)}</b>${d ? `<span>${inline(d, ctx)}</span>` : ''}</li>`).join('')}</ol>` +
      `${loop ? `<figcaption>${inline(leg, ctx)}</figcaption>` : ''}</figure>`;
  }
  if (tipo === 'steps') {
    const passos = [];
    for (const l of corpo) {
      const m = l.match(/^---\s+(.*)$/);
      if (m) passos.push({ t: m[1], c: [] });
      else if (passos.length) passos.at(-1).c.push(l);
    }
    return `<ol class="passos">${passos.map((p) => `<li><p class="passo-tit">${inline(p.t, ctx)}</p>${blocos(p.c, ctx)}</li>`).join('')}</ol>`;
  }
  if (tipo === 'cols') {
    const cols = [[]];
    for (const l of corpo) (l.trim() === '|||' ? cols.push([]) : cols.at(-1).push(l));
    return `<div class="cols">${cols.map((c) => `<div>${blocos(c, ctx)}</div>`).join('')}</div>`;
  }
  erros.push(`${ctx.onde}: bloco desconhecido :::${tipo}`);
  return '';
}

// Ficha de função: assinatura + campos "Recebe", "Devolve"...
function ficha(assinatura, corpo, ctx) {
  if (!assinatura) erros.push(`${ctx.onde}: :::funcao sem assinatura`);
  const campos = [];
  const re = new RegExp(`^(${CAMPOS_FICHA.join('|')}):\\s*(.*)$`);
  for (const l of corpo) {
    const m = l.match(re);
    if (m) campos.push({ rot: m[1], linhas: m[2] ? [m[2]] : [] });
    else if (campos.length) campos.at(-1).linhas.push(l);
    else if (l.trim()) erros.push(`${ctx.onde}: texto antes do primeiro campo em :::funcao (${l.trim().slice(0, 40)})`);
  }
  const classe = /^class\s/.test(assinatura);
  return `<div class="ficha"><p class="ficha-tit">${classe ? 'Ficha da classe' : 'Ficha da função'}</p>` +
    `<pre class="ficha-sig"><code class="ling-python">${realce(assinatura, 'python')}</code></pre>` +
    `<dl>${campos.map((c) => `<div><dt>${esc(c.rot)}</dt><dd>${blocos(c.linhas, ctx)}</dd></div>`).join('')}</dl></div>`;
}

// Exercício "faça na mão": enunciado aberto, dicas e solução escondidas (??? Rótulo)
function exercicio(titulo, corpo, ctx) {
  const partes = [{ rot: null, linhas: [] }];
  let emCodigo = false;
  for (const l of corpo) {
    if (/^\s*```/.test(l)) emCodigo = !emCodigo;
    const m = !emCodigo && l.match(/^\?\?\?\s+(.+)$/);
    if (m) partes.push({ rot: m[1].trim(), linhas: [] });
    else partes.at(-1).linhas.push(l);
  }
  if (partes.length < 2) erros.push(`${ctx.onde}: :::exercicio sem "??? Solução"`);
  const [enunciado, ...ocultas] = partes;
  return `<section class="exercicio"><p class="ex-tit"><span class="ico" aria-hidden="true"></span>Faça na mão${titulo ? `: ${inline(titulo, ctx)}` : ''}</p>` +
    blocos(enunciado.linhas, ctx) +
    ocultas.map((o) => `<details class="ex-oculto"><summary>${inline(o.rot, ctx)}</summary>${blocos(o.linhas, ctx)}</details>`).join('') + '</section>';
}

// Caderno Jupyter (.ipynb do projeto) mostrado com as saídas gravadas
const semAnsi = (t) => String(t).replace(/\u001b\[[0-9;]*m/g, '');
function saidaCelula(o) {
  if (o.output_type === 'stream') return `<pre class="saida${o.name === 'stderr' ? ' erro' : ''}">${esc(semAnsi([].concat(o.text).join('')).replace(/\s+$/, ''))}</pre>`;
  if (o.output_type === 'error') return `<pre class="saida erro">${esc(semAnsi(`${o.ename}: ${o.evalue}`))}</pre>`;
  const d = o.data || {};
  if (d['image/png']) return `<img class="saida-img" alt="Gráfico gerado pela célula" src="data:image/png;base64,${String([].concat(d['image/png']).join('')).replace(/\s/g, '')}">`;
  if (d['text/plain']) return `<pre class="saida">${esc(semAnsi([].concat(d['text/plain']).join('')).replace(/\s+$/, ''))}</pre>`;
  return '';
}
function blocoCaderno(rel, ctx) {
  const abs = path.join(PROJETO, rel);
  if (!fs.existsSync(abs)) { avisos.push(`${ctx.onde}: caderno ainda não gerado "${rel}"`); return `<p class="cel-aviso">Caderno em preparação: ${esc(rel)}</p>`; }
  let nb;
  try { nb = JSON.parse(fs.readFileSync(abs, 'utf8')); } catch (e) { erros.push(`${ctx.onde}: ${rel} não é um .ipynb válido`); return ''; }
  let n = 0;
  let semTitulo = true;   // o título "# Caderno N · ..." já é o título da lição: não repete
  const cels = nb.cells.map((c) => {
    const src = [].concat(c.source).join('');
    if (c.cell_type === 'markdown') {
      let linhas = src.split('\n');
      if (semTitulo && /^#\s/.test(linhas[0] || '')) { linhas = linhas.slice(1); while (linhas.length && !linhas[0].trim()) linhas.shift(); }
      semTitulo = false;
      linhas = linhas.map((l) => l.replace(/^(#{1,2})\s/, (_, h) => '#'.repeat(h.length + 1) + ' '));
      return `<div class="cel-md">${blocos(linhas, { ...ctx, semTermos: true })}</div>`;
    }
    if (c.cell_type !== 'code' || !src.trim()) return '';
    n++;
    const tags = (c.metadata && c.metadata.tags) || [];
    const saidas = (c.outputs || []).map(saidaCelula).join('');
    let rot = `Célula ${n}`;
    let aviso = '';
    if (tags.includes('requer-chave')) { rot += ' · chama o modelo'; aviso = '<p class="cel-aviso">Esta célula chama a API e precisa da sua chave. Rode no seu computador para ver a resposta.</p>'; }
    if (tags.includes('exercicio')) { rot += ' · exercício'; aviso = '<p class="cel-aviso ex">Exercício: no Jupyter, escreva o seu código nesta célula e rode o teste logo abaixo. A solução fica escondida depois do teste.</p>'; }
    const corpo = blocoCodigo(src, 'python', rot) + aviso + (saidas ? `<div class="saidas"><p class="saidas-tit">Saída</p>${saidas}</div>` : '');
    if (tags.includes('solucao')) return `<details class="cel-sol"><summary>Ver a solução (célula ${n})</summary>${corpo}</details>`;
    return `<div class="cel">${corpo}</div>`;
  });
  return `<div class="caderno"><p class="caderno-arq">${esc(rel)}</p>${cels.join('\n')}</div>`;
}

// ---------------------------------------------------------------- módulos
function frontMatter(txt, onde) {
  const m = txt.match(/^---\n([\s\S]*?)\n---\n/);
  if (!m) { erros.push(`${onde}: sem cabeçalho ---`); return [{}, txt]; }
  const fm = {};
  let chave = null;
  for (const l of m[1].split('\n')) {
    const item = l.match(/^\s*-\s+(.*)$/);
    if (item && chave) { (fm[chave] = Array.isArray(fm[chave]) ? fm[chave] : []).push(item[1].trim()); continue; }
    const kv = l.match(/^(\w+):\s*(.*?)\s*(?:#.*)?$/);
    if (kv) { chave = kv[1]; fm[chave] = kv[2]; }
  }
  return [fm, txt.slice(m[0].length)];
}

const LINHAS = { fundamentos: 'Linha Azul · Fundamentos', padroes: 'Linha Vermelha · Padrões agênticos',
  engenharia: 'Linha Amarela · Engenharia do agente', producao: 'Linha Verde · Produção',
  operacoes: 'Linha Laranja · Operações: MLOps, RAGOps e AgentOps',
  embreve: 'Em breve',
  laboratorio: 'Laboratório · Cadernos Jupyter', apendice: 'Apêndices' };

function lerModulo(arquivo) {
  const txt = fs.readFileSync(path.join(CONTEUDO, arquivo), 'utf8').replace(/\r\n/g, '\n');
  const [fm, resto] = frontMatter(txt, arquivo);
  for (const k of ['id', 'titulo', 'curto', 'linha', 'resumo']) if (!fm[k]) erros.push(`${arquivo}: falta "${k}" no cabeçalho`);
  if (fm.linha && !LINHAS[fm.linha]) erros.push(`${arquivo}: linha desconhecida "${fm.linha}"`);
  const licoes = [];
  let atual = null;
  for (const l of resto.split('\n')) {
    const m = l.match(/^@@\s*licao\s+([\w-]+)\s*\|\s*(.+?)\s*\|\s*(\d+)\s*min\s*$/);
    if (m) { atual = { slug: m[1], titulo: m[2], min: +m[3], linhas: [] }; licoes.push(atual); continue; }
    if (l.startsWith('@@')) erros.push(`${arquivo}: linha @@ mal formada: ${l}`);
    if (atual) atual.linhas.push(l);
  }
  if (!licoes.length) erros.push(`${arquivo}: nenhuma lição`);
  return {
    id: fm.id, titulo: fm.titulo, curto: fm.curto, linha: fm.linha, resumo: fm.resumo,
    objetivos: Array.isArray(fm.objetivos) ? fm.objetivos.map((o) => inline(o, { onde: arquivo, semTermos: true })) : [],
    licoes: licoes.map((li, k) => {
      const id = `${fm.id}-l${String(k + 1).padStart(2, '0')}`;
      const ctx = { onde: `${arquivo} › ${li.slug}`, idLicao: id, termos: new Set() };
      const html = blocos(li.linhas, ctx);
      if (!ctx.quizzes && !['apendice', 'laboratorio'].includes(fm.linha)) avisos.push(`${ctx.onde}: lição sem quiz`);
      const texto = html.replace(/<[^>]+>/g, ' ').replace(/&[a-z]+;|&#\d+;/g, ' ').replace(/\s+/g, ' ').trim();
      return { id, slug: li.slug, titulo: li.titulo, min: li.min, html, palavras: texto.split(' ').length, texto: texto.slice(0, 12000) };
    }),
  };
}

// ---------------------------------------------------------------- execução
const ordemArq = (f) => (f.startsWith('ap') ? 2 : f.startsWith('lab') ? 1 : 0);
const arquivos = fs.readdirSync(CONTEUDO).filter((f) => /^(m\d\d|lab|ap)-.*\.md$/.test(f)).sort((a, b) => ordemArq(a) - ordemArq(b) || a.localeCompare(b));
const modulos = arquivos.map(lerModulo);
const ids = new Set();
for (const m of modulos) { if (ids.has(m.id)) erros.push(`id de módulo repetido: ${m.id}`); ids.add(m.id); }
const glossario = G.entradas.map((e) => ({ id: e.id, termo: e.termo, sinonimos: e.sinonimos,
  def: blocos(e.def, { onde: `glossário › ${e.termo}`, idLicao: 'g', semTermos: true }) }));
const projeto = lerProjeto();
const destinos = new Set(['inicio', 'glossario', 'projeto', ...modulos.flatMap((m) => [m.id, ...m.licoes.map((l) => l.id)])]);
for (const l of linksInternos) if (!destinos.has(l.alvo)) erros.push(`${l.onde}: link interno para "#${l.alvo}", que não existe (use o id de uma lição, como #m05-l04)`);

for (const a of avisos) console.warn('aviso:', a);
if (erros.length) {
  console.error(`\n${erros.length} erro(s):`);
  for (const e of erros) console.error(' ✗', e);
  process.exit(1);
}

fs.mkdirSync(DIST, { recursive: true });
// Módulos planejados (estações cinzas do mapa): "número | curto | título | resumo", uma por linha
const emBreve = fs.existsSync(path.join(CONTEUDO, 'em-breve.md'))
  ? fs.readFileSync(path.join(CONTEUDO, 'em-breve.md'), 'utf8').split('\n').filter((l) => /^\d+\s*\|/.test(l)).map((l) => {
    const [num, curto, titulo, resumo] = l.split('|').map((s) => s.trim());
    return { num, curto, titulo, resumo };
  })
  : [];
const dados = { gerado: new Date().toISOString().slice(0, 10), linhas: LINHAS, modulos, glossario, projeto, emBreve };
fs.writeFileSync(path.join(DIST, 'content.js'), `window.CURSO=${JSON.stringify(dados)};\n`);
// script Python que recria a pasta do projeto (carregado só quando a pessoa pede)
const json = JSON.stringify(brutos).replace(/"""/g, '\\u0022""');
const script = `"""Cria a pasta projeto-atlas/ com todos os arquivos do curso Engenharia de IA.

Uso: salve este texto como criar_projeto.py e rode:  uv run python criar_projeto.py
"""
import json
from pathlib import Path

ARQUIVOS = json.loads(r"""${json}""")

raiz = Path("projeto-atlas")
for caminho, texto in ARQUIVOS.items():
    destino = raiz / caminho
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
print(f"Pronto: {len(ARQUIVOS)} arquivos em {raiz.resolve()}")
`;
fs.writeFileSync(path.join(DIST, 'projeto.js'), `window.PROJETO_SCRIPT=${JSON.stringify(script)};\n`);
for (const f of fs.readdirSync(APP)) fs.copyFileSync(path.join(APP, f), path.join(DIST, f));

const nLic = modulos.reduce((s, m) => s + m.licoes.length, 0);
const nPal = modulos.reduce((s, m) => s + m.licoes.reduce((t, l) => t + l.palavras, 0), 0);
const kb = (fs.statSync(path.join(DIST, 'content.js')).size / 1024).toFixed(0);
console.log(`ok: ${modulos.length} módulos, ${nLic} lições, ~${nPal.toLocaleString('pt-BR')} palavras, ${glossario.length} termos, ${projeto.length} arquivos do projeto, content.js ${kb} KB`);
