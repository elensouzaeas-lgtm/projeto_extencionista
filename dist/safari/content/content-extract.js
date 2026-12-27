/*
 * Integra — identificação do conteúdo principal.
 *
 * Usado por dois recursos:
 * - Modo de leitura: gera uma cópia limpa e sanitizada do conteúdo principal.
 * - Leitura em voz alta: lista os blocos de texto (parágrafos, títulos, itens)
 *   que devem ser lidos e destacados, ignorando menus, anúncios e formulários.
 *
 * Nada é removido da página original: o modo de leitura trabalha sobre um clone.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});
  const util = INTEGRA.util;

  const MIN_TEXTO = 200;
  const MAX_BLOCOS = 400;

  const SELETOR_BLOCOS = "h1, h2, h3, h4, h5, h6, p, li, blockquote, figcaption, pre, td, th, dt, dd";

  const SELETOR_EXCLUIDO =
    "nav, aside, footer, form, button, select, textarea, input, script, style, noscript, template, " +
    "[role='navigation'], [role='complementary'], [role='contentinfo'], [role='search'], " +
    "[role='dialog'], [role='alertdialog'], [role='menu'], [role='menubar'], [role='toolbar'], " +
    "[aria-hidden='true'], [hidden]";

  const TAGS_EXCLUIDAS = new Set([
    "script", "style", "noscript", "template", "nav", "aside", "footer", "header",
    "form", "button", "select", "textarea", "input", "iframe", "svg", "canvas",
    "video", "audio", "object", "embed", "dialog", "menu", "link", "meta"
  ]);

  const ROLES_EXCLUIDAS = new Set([
    "navigation", "banner", "contentinfo", "complementary", "search", "dialog",
    "alertdialog", "menu", "menubar", "toolbar"
  ]);

  const BLOCOS_INTERNOS = new Set([
    "h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote", "figcaption",
    "pre", "td", "th", "dt", "dd", "ul", "ol", "table", "section", "article"
  ]);

  // Seletores removidos do clone do modo de leitura.
  const SELETOR_REMOVER = [
    "script", "style", "noscript", "template", "iframe", "object", "embed",
    "canvas", "svg", "video", "audio", "source", "track", "map", "area",
    "form", "button", "input", "select", "textarea", "option", "optgroup",
    "datalist", "output", "progress", "meter", "fieldset", "legend", "label",
    "nav", "aside", "footer", "dialog", "menu",
    "[role='navigation']", "[role='banner']", "[role='contentinfo']",
    "[role='complementary']", "[role='search']", "[role='dialog']",
    "[role='alertdialog']", "[role='menu']", "[role='menubar']", "[role='toolbar']",
    "[aria-hidden='true']", "[hidden]", ".integra-aviso", "#integra-reader-root"
  ].join(", ");

  // Dicas de classes/ids que costumam indicar lixo (anúncios, menus, avisos...).
  const REGEX_RUIM =
    /(^|[-_\s])(ads?|advert|advertisement|adsbygoogle|adsense|publicidade|patrocinad[oa]s?|patrocinio|banner|cookies?|consent|consentimento|lgpd|newsletter|compartilhar|social-share|share-buttons|share-tools|sharing|social-links|redes-sociais|relacionad[oa]s|related-posts|related-articles|recommended|recomendad[oa]s|comments?|comentarios|comentários|promo|promocao|promoção|popup|modal|subscribe|inscricao|inscrição|paywall|breadcrumb|breadcrumbs|migalhas|pagination|paginacao|paginação|sidebar|widget|sponsor|anuncio|anuncios|anúncio|anúncios|outbrain|taboola|skip-link|pular-conteudo)([-_\s]|$)/i;

  const REGEX_BOM =
    /(^|[-_\s])(article|artigo|conteudo|conteúdo|content|post|entry|texto|text|materia|matéria|noticia|notícia|reportagem|story|body|main|principal|leitura|read)([-_\s]|$)/i;

  const REGEX_CABECALHO_SITE =
    /(site-header|topo|cabecalho|cabeçalho|navbar|nav-|main-header|global-header|topbar|top-bar|menu-principal|main-menu)/i;

  const ATRIBUTOS_PERMITIDOS = {
    a: ["href", "title", "hreflang", "lang"],
    img: ["src", "srcset", "sizes", "alt", "title", "loading"],
    source: ["srcset", "sizes", "type", "media"],
    td: ["colspan", "rowspan", "headers"],
    th: ["colspan", "rowspan", "headers", "scope", "abbr"],
    ol: ["start", "reversed", "type"],
    li: ["value"],
    time: ["datetime"],
    blockquote: ["cite"],
    q: ["cite"],
    details: ["open"],
    abbr: ["title"]
  };
  const ATRIBUTOS_GLOBAIS = ["lang", "dir", "title"];

  // ---------------------------------------------------------------------
  // Identificação do conteúdo principal
  // ---------------------------------------------------------------------

  function textoDe(elemento) {
    return util.textoLimpo(elemento ? elemento.textContent : "");
  }

  function idEClasse(el) {
    return ((el.getAttribute("id") || "") + " " + (el.getAttribute("class") || "")).trim();
  }

  function candidatoValido(el) {
    if (!el || el.nodeType !== 1) return false;
    if (el === el.ownerDocument.body || el === el.ownerDocument.documentElement) return true;
    if (typeof el.closest !== "function") return false;
    return !el.closest(
      "nav, aside, footer, form, [role='navigation'], [role='complementary'], " +
        "[role='contentinfo'], [role='search'], [role='banner'], [aria-hidden='true'], [hidden]"
    );
  }

  function avaliarItens(el) {
    let texto = 0;
    let links = 0;
    let uteis = 0;
    const itens = el.querySelectorAll("p, pre, blockquote, li, h2, h3, h4, h5, h6");
    for (const item of itens) {
      const excluido = item.closest(SELETOR_EXCLUIDO);
      if (excluido && el.contains(excluido)) continue;
      const t = textoDe(item);
      if (t.length < 20) continue;
      texto += t.length;
      uteis += 1;
      let tamanhoLinks = 0;
      const linksItem = item.querySelectorAll("a");
      for (const a of linksItem) tamanhoLinks += textoDe(a).length;
      links += Math.min(tamanhoLinks, t.length);
    }
    const densidade = texto > 0 ? Math.min(links / texto, 0.98) : 0;
    return { texto, densidade, uteis };
  }

  function pontuar(el) {
    const av = avaliarItens(el);
    if (av.texto < 80) return -Infinity;
    const dica = idEClasse(el);
    let bonus = 0;
    if (el.matches("article, main, [role='main'], [itemprop='articleBody']")) bonus += 900;
    if (dica && REGEX_BOM.test(dica)) bonus += 150;
    if (dica && REGEX_RUIM.test(dica)) bonus -= 700;
    return av.texto * (1 - av.densidade) + av.uteis * 12 + bonus;
  }

  function melhorCandidato(lista) {
    const avaliados = [];
    for (const el of lista) {
      if (!candidatoValido(el)) continue;
      const score = pontuar(el);
      if (score > 0) avaliados.push({ el, score });
    }
    if (!avaliados.length) return null;
    avaliados.sort((a, b) => b.score - a.score);
    let melhor = avaliados[0];
    // Se um descendente tem pontuação quase igual, ele é mais específico
    // (inclui menos lixo ao redor do conteúdo).
    for (let i = 1; i < avaliados.length && i < 12; i += 1) {
      const cand = avaliados[i];
      if (cand.score < melhor.score * 0.9) break;
      if (melhor.el.contains(cand.el) && cand.el.querySelectorAll("p, li, h2, h3").length > 0) {
        melhor = cand;
      }
    }
    return melhor.el;
  }

  function encontrarPrincipal(doc) {
    const documento = doc || document;
    const semanticos = Array.from(
      documento.querySelectorAll("article, main, [role='main'], [itemprop='articleBody']")
    );
    const porSemantica = melhorCandidato(semanticos);
    if (porSemantica) return porSemantica;

    const genericos = Array.from(documento.querySelectorAll("section, div")).filter(
      (el) => el.querySelector("p") && textoDe(el).length >= 80
    );
    const porScore = melhorCandidato(genericos);
    if (porScore) return porScore;

    return null;
  }

  function descobrirTitulo(doc, principal) {
    const h1 = principal ? principal.querySelector("h1") : null;
    if (h1) {
      const t = textoDe(h1);
      if (t) return { titulo: t, h1 };
    }
    const metaOg = doc.querySelector("meta[property='og:title']");
    if (metaOg) {
      const t = textoLimpoAtributo(metaOg.getAttribute("content"));
      if (t) return { titulo: t, h1: null };
    }
    const metaTwitter = doc.querySelector("meta[name='twitter:title']");
    if (metaTwitter) {
      const t = textoLimpoAtributo(metaTwitter.getAttribute("content"));
      if (t) return { titulo: t, h1: null };
    }
    const h1Doc = doc.querySelector("h1");
    if (h1Doc && candidatoValido(h1Doc)) {
      const t = textoDe(h1Doc);
      if (t) return { titulo: t, h1: null };
    }
    return { titulo: textoLimpoAtributo(doc.title) || "Modo de leitura", h1: null };
  }

  function textoLimpoAtributo(valor) {
    return util.textoLimpo(valor);
  }

  // ---------------------------------------------------------------------
  // Clone limpo e sanitizado para o modo de leitura
  // ---------------------------------------------------------------------

  function desembrulhar(el) {
    const pai = el.parentNode;
    if (!pai) return;
    while (el.firstChild) pai.insertBefore(el.firstChild, el);
    pai.removeChild(el);
  }

  function prepararImagem(img) {
    const candidatos = ["src", "data-src", "data-lazy-src", "data-original", "data-original-src", "data-url", "data-lazy"];
    let src = "";
    for (const atributo of candidatos) {
      const valor = (img.getAttribute(atributo) || "").trim();
      if (valor && !/^data:image\/(gif|svg\+xml)/i.test(valor)) {
        src = valor;
        break;
      }
    }
    if (!src) {
      const srcset = img.getAttribute("data-srcset") || img.getAttribute("data-lazy-srcset") || "";
      if (srcset) img.setAttribute("srcset", srcset);
      const altSrc = img.getAttribute("data-src") || img.getAttribute("data-lazy-src") || "";
      if (altSrc) src = altSrc;
    }
    if (src) {
      img.setAttribute("src", src);
    } else {
      const atual = (img.getAttribute("src") || "").trim();
      if (!atual || /^data:image\/(gif|svg\+xml)/i.test(atual)) img.setAttribute("data-integra-sem-imagem", "1");
    }
  }

  function deveRemoverCabecalho(el) {
    if (el.matches("[role='banner']")) return true;
    const dica = (idEClasse(el) || "").toLowerCase();
    if (REGEX_CABECALHO_SITE.test(dica) && !el.querySelector("h1")) return true;
    const texto = textoDe(el);
    if (!texto) return true;
    let links = 0;
    const ancoras = el.querySelectorAll("a");
    for (const a of ancoras) links += textoDe(a).length;
    if (links / texto.length > 0.5) return true;
    if (!el.querySelector("h1, h2, h3, p")) return true;
    return false;
  }

  function construirClone(principal, titulo) {
    const clone = principal.cloneNode(true);
    clone.querySelectorAll(SELETOR_REMOVER).forEach((n) => n.remove());

    const textoTotal = textoDe(clone).length || 1;
    const todos = Array.from(clone.querySelectorAll("*"));

    for (const el of todos) {
      if (!clone.contains(el)) continue;
      const tag = el.tagName.toLowerCase();
      const dica = idEClasse(el);
      if (dica && REGEX_RUIM.test(dica)) {
        const tamanho = textoDe(el).length;
        // Nunca remove um bloco que concentra a maior parte do texto
        // (protege "layout-with-sidebar" e nomes parecidos em contêineres).
        if (tamanho < textoTotal * 0.5) {
          el.remove();
          continue;
        }
      }
      if (tag === "header") {
        if (deveRemoverCabecalho(el)) {
          el.remove();
          continue;
        }
      }
      if (tag === "a") {
        const href = (el.getAttribute("href") || "").trim();
        const soAncora = !href || href.startsWith("#") || /^(javascript|data|vbscript):/i.test(href);
        if (soAncora) {
          desembrulhar(el);
          continue;
        }
      }
      if (tag === "img") {
        prepararImagem(el);
        continue;
      }
      if (tag === "source") {
        const srcset = el.getAttribute("data-srcset") || el.getAttribute("data-lazy-srcset") || "";
        if (srcset) el.setAttribute("srcset", srcset);
        continue;
      }
      if (tag.includes("-")) {
        desembrulhar(el);
        continue;
      }
      for (const filho of Array.from(el.children || [])) {
        if (filho.tagName.toLowerCase() === "source") {
          const srcset = filho.getAttribute("data-srcset") || filho.getAttribute("data-lazy-srcset") || "";
          if (srcset) filho.setAttribute("srcset", srcset);
        }
      }
    }

    // Sanitiza atributos: remove id, class, style, on*, data-* etc.
    const restantes = [clone].concat(Array.from(clone.querySelectorAll("*")));
    for (const el of restantes) {
      if (el !== clone && !clone.contains(el)) continue;
      const tag = el.tagName.toLowerCase();
      const permitidos = ATRIBUTOS_PERMITIDOS[tag] || [];
      for (const atributo of Array.from(el.attributes)) {
        const nome = atributo.name.toLowerCase();
        if (ATRIBUTOS_GLOBAIS.includes(nome) || permitidos.includes(nome)) continue;
        if (nome === "data-integra-sem-imagem") continue;
        el.removeAttribute(atributo.name);
      }
      if (tag === "img") {
        if (el.getAttribute("data-integra-sem-imagem") === "1") {
          el.remove();
          continue;
        }
        if (!el.hasAttribute("alt")) el.setAttribute("alt", el.getAttribute("title") || "");
      }
    }

    // Remove o primeiro h1 quando ele é o título exibido separadamente.
    if (titulo) {
      const primeiroH1 = clone.querySelector("h1");
      if (primeiroH1 && textoDe(primeiroH1).toLowerCase() === titulo.toLowerCase()) {
        primeiroH1.remove();
      }
    }

    // Remove elementos vazios (de baixo para cima).
    const removiveis = new Set([
      "div", "span", "section", "article", "p", "header", "figure", "figcaption",
      "blockquote", "ul", "ol", "li", "table", "thead", "tbody", "tfoot", "tr", "td", "th"
    ]);
    const descendentes = Array.from(clone.querySelectorAll("*")).reverse();
    for (const el of descendentes) {
      if (!clone.contains(el)) continue;
      if (!removiveis.has(el.tagName.toLowerCase())) continue;
      if (textoDe(el)) continue;
      if (el.querySelector("img, picture, table, hr")) continue;
      el.remove();
    }

    return clone;
  }

  /**
   * Analisa a página e devolve o conteúdo principal + versão limpa.
   * Retorna { ok: false, motivo: "sem_conteudo" } quando não há texto suficiente.
   */
  function analisar(doc) {
    const documento = doc || document;
    let principal = encontrarPrincipal(documento);
    let usandoBody = false;
    if (!principal && documento.body) {
      principal = documento.body;
      usandoBody = true;
    }
    if (!principal) return { ok: false, motivo: "sem_conteudo" };

    const infoTitulo = descobrirTitulo(documento, usandoBody ? documento.body : principal);
    let clone = construirClone(principal, infoTitulo.titulo);
    let texto = textoDe(clone);

    if (texto.length < MIN_TEXTO && !usandoBody && documento.body) {
      // O candidato semântico pode ser só um cartão pequeno; tenta o corpo.
      const alternativa = construirClone(documento.body, infoTitulo.titulo);
      const textoAlternativa = textoDe(alternativa);
      if (textoAlternativa.length >= MIN_TEXTO) {
        principal = documento.body;
        clone = alternativa;
        texto = textoAlternativa;
        usandoBody = true;
      }
    }

    if (texto.length < MIN_TEXTO) {
      return {
        ok: false,
        motivo: "sem_conteudo",
        titulo: infoTitulo.titulo,
        caracteres: texto.length
      };
    }

    return {
      ok: true,
      titulo: infoTitulo.titulo,
      conteudo: clone,
      principal,
      texto,
      caracteres: texto.length,
      site: (documento.location && documento.location.hostname) || "",
      usandoBody
    };
  }

  // ---------------------------------------------------------------------
  // Blocos para leitura em voz alta
  // ---------------------------------------------------------------------

  function estaExcluido(el) {
    const tag = el.tagName ? el.tagName.toLowerCase() : "";
    if (TAGS_EXCLUIDAS.has(tag)) return true;
    const role = (el.getAttribute && el.getAttribute("role") || "").toLowerCase();
    if (ROLES_EXCLUIDAS.has(role)) return true;
    if (el.hidden) return true;
    if (el.getAttribute && el.getAttribute("aria-hidden") === "true") return true;
    return false;
  }

  function textoDoBloco(el) {
    const partes = [];
    (function caminhar(node) {
      for (const filho of node.childNodes) {
        if (filho.nodeType === 3) {
          partes.push(filho.nodeValue || "");
        } else if (filho.nodeType === 1) {
          const tag = filho.tagName.toLowerCase();
          if (tag === "br") {
            partes.push(" ");
            continue;
          }
          if (estaExcluido(filho)) continue;
          if (BLOCOS_INTERNOS.has(tag)) continue;
          caminhar(filho);
        }
      }
    })(el);
    return util.textoLimpo(partes.join(" "));
  }

  function dividirTexto(texto, maximo) {
    const limite = maximo || 220;
    const limpo = util.textoLimpo(texto);
    if (!limpo) return [];
    if (limpo.length <= limite) return [limpo];

    const frases = limpo.match(/[^.!?…]+(?:[.!?…]+["'”’)\]]*|$)/g) || [limpo];
    const partes = [];
    let atual = "";

    function empurrarLonga(frase) {
      let resto = frase;
      while (resto.length > limite) {
        let corte = resto.lastIndexOf(" ", limite);
        const virgula = Math.max(resto.lastIndexOf(", ", limite), resto.lastIndexOf("; ", limite), resto.lastIndexOf(": ", limite));
        if (virgula > limite * 0.5) corte = virgula + 1;
        if (corte < limite * 0.5) corte = limite;
        partes.push(resto.slice(0, corte).trim());
        resto = resto.slice(corte).trim();
      }
      if (resto) partes.push(resto);
    }

    for (const bruta of frases) {
      const frase = bruta.trim();
      if (!frase) continue;
      if (frase.length > limite) {
        if (atual) {
          partes.push(atual);
          atual = "";
        }
        empurrarLonga(frase);
      } else if (atual && (atual + " " + frase).length > limite) {
        partes.push(atual);
        atual = frase;
      } else {
        atual = atual ? atual + " " + frase : frase;
      }
    }
    if (atual) partes.push(atual);
    return partes.filter(Boolean);
  }

  /**
   * Blocos dentro de áreas de ruído (comentários, anúncios, relacionados...)
   * ficam de fora da leitura em voz alta, assim como já saem do modo de
   * leitura. A raiz só é excluída se não for o <body> e tiver cara de ruído
   * sem cara de conteúdo.
   */
  function dentroDeAreaDeRuido(el, raiz) {
    let atual = el;
    while (atual && atual.nodeType === 1) {
      const dica = idEClasse(atual);
      if (atual === raiz) {
        if (raiz === document.body || !dica) return false;
        return REGEX_RUIM.test(dica) && !REGEX_BOM.test(dica);
      }
      if (dica && REGEX_RUIM.test(dica) && !REGEX_BOM.test(dica)) return true;
      atual = atual.parentElement;
    }
    return false;
  }

  /**
   * Lista blocos legíveis dentro de `raiz` (elemento da página ou conteúdo do
   * leitor). Cada bloco é dividido em trechos curtos para a síntese de voz.
   * Retorno: [{ texto, elemento }]
   */
  function blocosParaLeitura(raiz) {
    if (!raiz || raiz.nodeType !== 1) return [];
    const candidatos = [];
    if (raiz.matches(SELETOR_BLOCOS)) candidatos.push(raiz);
    candidatos.push(...raiz.querySelectorAll(SELETOR_BLOCOS));

    const blocos = [];
    const vistos = new Set();
    for (const el of candidatos) {
      if (blocos.length >= MAX_BLOCOS) break;
      if (vistos.has(el)) continue;
      vistos.add(el);
      const excluido = el.closest(SELETOR_EXCLUIDO);
      if (excluido && raiz.contains(excluido)) continue;
      if (dentroDeAreaDeRuido(el, raiz)) continue;
      if (!util.estaVisivel(el)) continue;
      const texto = textoDoBloco(el);
      if (texto.length < 2) continue;
      if (!/[\p{L}\p{N}]/u.test(texto)) continue;
      const trechos = dividirTexto(texto, 220);
      for (const trecho of trechos) {
        if (blocos.length >= MAX_BLOCOS) break;
        blocos.push({ texto: trecho, elemento: el });
      }
    }
    return blocos;
  }

  INTEGRA.extract = {
    MIN_TEXTO,
    encontrarPrincipal,
    analisar,
    construirClone,
    blocosParaLeitura,
    dividirTexto
  };
})();
