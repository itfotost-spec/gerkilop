function _gkRoot() { return (location.pathname.indexOf('/products/') !== -1 || location.pathname.indexOf('/articles/') !== -1) ? '../' : ''; }
/* АртСтудия PDF. Один файл для всех страниц / Shared vanilla JS. No framework or network requests for forms. */
(() => {
  'use strict';
  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  // ОПЛАТА / PAYMENT. Можно один раз вставить ссылки ЮKassa между кавычками ниже
  // или заменить href="#payment" у меток <!-- PRODUMUS LINK --> в HTML.
  // Set YooKassa URLs here for all pages or change individual href values at the HTML markers.
  // An empty URL opens a local sample instead of imitating checkout.
  const paymentLinks = { streets: '', week: '', order: '', paint: '' };

  // ТОВАРЫ / PRODUCTS. Имена файлов: assets/images/ID.webp, assets/pages/ID-1.webp … ID-3.webp.
  // Free samples only: assets/print/ID.pdf. Paid files are NOT part of the public site.
  const products = {
    streets: {name: 'Уютные улочки', kind: 'Раскраски', desc: 'Городские пейзажи с маленькими кафе, книжными лавками и цветущими балконами.', tags: 'раскраска для взрослых антистресс'},
    week: {name: 'Моя неделя', kind: 'Планеры', desc: 'Недельные развороты, планы на день и трекеры привычек.', tags: 'планирование ежедневник календарь'},
    order: {name: 'Дом в порядке', kind: 'Чек-листы', desc: 'Удобные списки дел для кухни, прихожей, рабочего места и других уголков дома.', tags: 'порядок уборка чеклисты'},
    paint: {name: 'Акварель с нуля', kind: 'Руководства', desc: 'Пошаговые упражнения с красками, примеры палитр и место для своих цветовых проб.', tags: 'акварель краски рисование творчество'}
  };
  const bonusPages = ['streets-3', 'week-2', 'order-3'];

  // ДОПОЛНИТЕЛЬНЫЕ СТАТЬИ / ADDITIONAL ARTICLES. Replace text, image names and two product IDs per story here.
  // The first article lives in article-sample.html so it also works without JavaScript.
  const stories = {
    rest: {title: 'Раскраски для взрослых: как отдохнуть за 15 минут', topic: 'Антистресс и отдых', image: 'botany'},
    week: {
      title: 'Как спланировать неделю и оставить время для себя', topic: 'Планирование', image: 'planning', alt: 'Чистые листы недельного планера',
      lead: 'Разворот на семь дней помогает увидеть не только список дел, но и свободные окна. Попробуйте составить план, который легко менять по ходу недели.',
      parts: [
        ['Сначала соберите дела на одном листе', 'Выпишите всё, что вспоминается: от встречи во вторник до покупки бумаги для принтера. Пока не привязывайте дела к дням. Когда список готов, обведите то, у чего уже есть точное время.', 'Проверьте отдельно домашние дела. Небольшие задачи вроде смены полотенец или проверки запасов чая удобно вынести в повторяющийся чек-лист. Так они не будут занимать всё место на недельном развороте.'],
        ['Нанесите на план опорные точки', 'Внесите в календарь встречи, занятия, поездки и другие договорённости. Оставьте вокруг них время на дорогу и переход от одного дела к другому. Теперь легче понять, сколько у вас действительно свободных часов.', 'Для каждого дня выберите одно дело, которое больше всего хочется закончить. Запишите его в первой строке. Две следующие оставьте для коротких задач. Попробуйте хотя бы один вечер не занимать ничем заранее.'],
        ['Оставьте место для перемен', 'В конце дня перечитайте список. Что-то можно перенести, а что-то уже потеряло смысл. Если одна и та же задача кочует по развороту, замените её первым маленьким шагом. Вместо «разобрать фотографии» запишите «выбрать десять кадров за август».', 'В воскресенье отметьте, какой день оказался самым удобным. Вспомните, сколько в нём было встреч, пауз и мелких дел. Эту пропорцию можно взять за основу следующей недели.']
      ],
      extra: 'journal', caption: 'Обозначьте в плане время на прогулку или пару страниц любимого дневника.', kits: ['order', 'week']
    },
    home: {
      title: 'Порядок на рабочем столе: с чего начать', topic: 'Идеи для дома', image: 'home', alt: 'Светлый стол, книги и ветви оливы в вазе',
      lead: 'Чтобы сесть и сразу начать рисовать, порой достаточно освободить место для одного листа. Разбираем стол небольшими шагами.',
      parts: [
        ['Найдите место для чистого листа', 'Снимите со стола всё, что можно унести одной рукой. Протрите поверхность, положите перед собой лист А4 и подвигайте его. Удобно ли тянуться за карандашом? Не падает ли на рисунок тень от руки?', 'Если вы правша, попробуйте поставить лампу слева. Если левша — справа. Оставьте рядом с листом место, чтобы положить несколько карандашей или кисть.'],
        ['Верните только то, что нужно сегодня', 'Возьмите три небольшие ёмкости: стакан для инструментов, лоток для чистых листов и папку для работ. В стакан поставьте только те карандаши, которыми пользуетесь чаще всего. Остальные уберите в ящик.', 'Незаконченные работы сложите в отдельную папку. На верхний лист положите записку с названием следующего шага. Например, «добавить тени под деревьями». Так будет проще продолжить рисунок.'],
        ['Придумайте короткий ритуал', 'Перед тем как встать из-за стола, уберите обрезки, промойте кисти и сложите принадлежности на место. Если времени мало, начните хотя бы с одной вещи.', 'Вернитесь к столу через пару дней и посмотрите, где снова появилась стопка бумаг. Возможно, именно там стоит поставить лоток. Систему проще подстроить под привычки, чем каждый раз идти против них.']
      ],
      extra: 'painting', caption: 'На столе остались только краски, бумага и кисть для сегодняшнего этюда.', kits: ['paint', 'order']
    },
    paint: {
      title: 'Первая акварель: три упражнения с цветом', topic: 'Антистресс и отдых', image: 'painting', alt: 'Ботанический этюд и палитра с акварелью',
      lead: 'Понадобятся две краски, кисть, вода и несколько полосок плотной бумаги. На них попробуем увидеть, как меняются оттенки.',
      parts: [
        ['Один цвет — пять оттенков', 'Нарисуйте пять квадратов. Разведите немного синей краски и закрасьте первый. Добавьте в смесь каплю чистой воды и переходите к следующему. Повторяйте, пока не получится переход от глубокого синего к почти прозрачному.', 'Если пока не хочется придумывать сюжет, возьмите готовый контурный рисунок. Подберите пять тонов для ставней на доме или лепестков одного цветка.'],
        ['Найдите зелёный своей мечты', 'На одном краю палитры разведите жёлтый, на другом — синий. Понемногу добавляйте синий к жёлтому, перенося каждый новый оттенок на бумагу. Дождитесь высыхания и поднесите полоску к листьям комнатного растения.', 'Попробуйте повторить самый близкий оттенок в большем количестве. Подпишите под образцом названия красок и примерные пропорции.'],
        ['Сравните сухую и влажную бумагу', 'На сухом листе сделайте один мазок. Рядом проведите чистой влажной кистью, а затем добавьте тот же цвет, пока бумага ещё блестит. Посмотрите, где контур остался резким, а где краска растеклась мягче.', 'Оставьте пробы сохнуть на ровной поверхности. Сохраните их в папке, чтобы в следующий раз было проще выбрать подходящий оттенок и способ нанесения.']
      ],
      extra: 'frames', caption: 'Из нескольких проб можно собрать маленькую серию работ для дома.', kits: ['streets', 'paint']
    },
    journal: {
      title: 'Как вести творческий дневник каждый день', topic: 'Планирование', image: 'journal', alt: 'Зарисовка ромашки на открытой странице',
      lead: 'Дневник можно начать с одной линии, случайного пятна краски или короткой заметки. Вот как найти место для этой привычки в обычном дне.',
      parts: [
        ['Выберите маленький формат', 'Разделите страницу на семь прямоугольников. В каждом поместится небольшой рисунок и одно слово о прошедшем дне. В понедельник обведите любимую чашку, во вторник попробуйте нарисовать вид из окна.', 'Подготовьте несколько идей для тех дней, когда сложно начать. Можно повторить деталь из любимой иллюстрации, подобрать цвета для листьев или просто раскрасить один фрагмент.'],
        ['Привяжите рисунок к привычному делу', 'Положите блокнот и карандаш рядом с тем местом, где обычно пьёте утренний чай. Пока чай остывает, сделайте пару штрихов. Не нужно каждый раз доставать все материалы.', 'Если удобнее рисовать вечером, положите дневник рядом с книгой. На полях можно зарисовать вещь или место, которое особенно запомнилось из прочитанного.'],
        ['Раз в неделю перелистывайте страницы', 'Отметьте понравившиеся сочетания цветов. Какую деталь хочется повторить? Нарисуйте её чуть крупнее или попробуйте другой материал.', 'День без рисунка можно оставить пустым. Если вам важен ритм, отмечайте короткие занятия в трекере привычек, а не количество законченных работ.']
      ],
      extra: 'planning', caption: 'Для короткой зарисовки иногда хватает свободного поля в ежедневнике.', kits: ['streets', 'week']
    },
    frames: {
      title: 'Своя галерея: как оформить рисунки дома', topic: 'Идеи для дома', image: 'frames', alt: 'Серия акварелей на светлой стене',
      lead: 'Любимые рисунки можно достать из папки и собрать в небольшую серию. Рассказываем, как примерить композицию до того, как она окажется на стене.',
      parts: [
        ['Подберите три работы', 'Разложите рисунки на светлой поверхности. Выберите один, который хочется видеть каждый день. Подберите к нему ещё два с похожей палитрой, сюжетом или толщиной линий.', 'Попробуйте объединить городские зарисовки одним цветом. Например, повторите синий в ставнях, цветочном горшке и маленьком пятне моря.'],
        ['Примерьте рамки из бумаги', 'Из ненужных листов вырежьте прямоугольники по внешнему размеру рам. Разложите их на полу и сделайте фотографию сверху. Сравните две композиции: в линию и свободным треугольником.', 'Чтобы работы воспринимались как серия, начните с равных промежутков между ними. Обратите внимание на поля внутри рам: маленький эскиз можно выделить широким светлым паспарту.'],
        ['Учитывайте освещение', 'Для бумажных работ лучше выбрать место без прямых солнечных лучей. Посмотрите на стену утром и вечером. Если отражение окна перекрывает рисунок, попробуйте другую высоту или соседнюю стену.', 'Оставшиеся работы храните в плоской папке. Раз в сезон меняйте одну из картин — так небольшая галерея будет расти вместе с вашей коллекцией.']
      ],
      extra: 'home', caption: 'Небольшая работа в рамке хорошо смотрится и на полке над столом.', kits: ['streets', 'paint']
    }
  };

  // SVG-иконки / Shared inline sprite, including when pages are opened from disk.
  const paths = {
    search: '<circle cx="10.6" cy="10.6" r="7.65"/><path d="m16.5 16.5 5 5"/>',
    heart: '<path d="M20.8 5.5c-2.3-2.5-6.1-2.3-8.2-.1l-.6.7-.7-.7C9.2 3.2 5.5 3 3.2 5.5.9 8 1.4 11.8 4 14.5l8 7 8-7c2.6-2.7 3.1-6.5.8-9Z"/>',
    menu: '<path d="M3 5.8h18M3 12h18M3 18.2h18"/>',
    right: '<path d="M3.5 12h17m-6.8-6.8 6.8 6.8-6.8 6.8"/>',
    left: '<path d="M20.5 12h-17m6.8-6.8L3.5 12l6.8 6.8"/>',
    up: '<path d="M12 21V3m-7 7 7-7 7 7"/>',
    download: '<path d="M12 3v12m-5-5 5 5 5-5M3.5 15v3a2.5 2.5 0 0 0 2.5 2.5h12a2.5 2.5 0 0 0 2.5-2.5v-3"/>',
    close: '<path d="m5.5 5.5 13 13m0-13-13 13"/>',
    zoom: '<circle cx="10.5" cy="10.5" r="7.5"/><path d="M16 16l5.5 5.5M7.5 10.5h6m-3-3v6"/>',
    check: '<circle cx="12" cy="12" r="9"/><path d="m8 12 2.8 2.8 5.3-5.4"/>',
    cookie: '<path d="M12 2.2a9.8 9.8 0 1 0 9.8 9.8c-2.9.2-5.1-1.1-5.4-3.8-3.2-.2-4.7-2.7-4.4-6Z"/><path stroke-width="2.6" d="M7.3 9h.05M10.4 15.6h.05M15.8 14h.05"/>'
  };
  document.body.insertAdjacentHTML('afterbegin', `<svg width="0" height="0" aria-hidden="true" style="position:absolute"><defs>${Object.entries(paths).map(([id, path]) => `<symbol viewBox="0 0 24 24" id="i-${id}">${path}</symbol>`).join('')}</defs></svg>`);
  const icon = id => `<svg class="icon" aria-hidden="true"><use href="#i-${id}"/></svg>`;
  const productIDs = Object.keys(products);
  const articleURL = id => `./article-sample.html${id === 'rest' ? '' : '?article=' + id}`;
  const picture = id => `./assets/images/${id}.webp`;
  const download = (file, caption) => `<a class="button primary" href="./assets/print/${file}.pdf" download="АртСтудия PDF — ${products[file]?.name || 'Дополнительный набор'}.pdf">${icon('download')}${caption}</a>`;

  // Тот же шаблон, другой выпуск / Apply a known story only; never render input from the URL directly.
  const storyRoot = one('#story');
  const storyID = new URLSearchParams(location.search).get('article');
  if (storyRoot && Object.hasOwn(stories, storyID) && stories[storyID].parts) {
    const story = stories[storyID];
    document.title = story.title + ' — АртСтудия PDF';
    one('meta[name="description"]').content = story.lead;
    one('h1', storyRoot).textContent = story.title;
    one('[data-topic]').textContent = story.topic;
    one('.lead').textContent = story.lead;
    one('.story-hero').src = picture(story.image);
    one('.story-hero').alt = story.alt;
    one('.story-figure img').src = picture(story.extra);
    one('.story-figure img').alt = story.caption;
    one('figcaption').textContent = story.caption;
    all('[data-part]').forEach((part, index) => {
      part.replaceChildren(...story.parts[index].map((text, i) => {
        const element = document.createElement(i ? 'p' : 'h2');
        element.textContent = text;
        return element;
      }));
    });
    all('[data-kit]').forEach((card, index) => {
      const id = story.kits[index];
      const product = products[id];
      const buy = one('[data-buy]', card);
      if (card.dataset.kit !== id) buy.href = '#payment';
      card.dataset.kit = buy.dataset.buy = id;
      one('img', card).src = picture(id);
      one('img', card).alt = 'Обложка «' + product.name + '»';
      one('.category', card).textContent = product.kind;
      one('h3', card).textContent = product.name;
      one('.kit-note', card).textContent = product.desc;
    });
    one('.signup-form').dataset.file = story.kits[1];
  }
  all('[data-buy]').forEach(link => {
    const url = paymentLinks[link.dataset.buy];
    if (url && link.getAttribute('href') === '#payment') link.href = url;
  });

  // Фильтры каталога и журнала / Instant filtering with accessible pressed states.
  function selectFilter(section, filter) {
    all('[data-filter]', section).forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === filter)));
    all('[data-kind]', section).forEach(card => { card.hidden = filter !== 'all' && card.dataset.kind !== filter; });
  }
  all('[data-filter-section]').forEach(section => {
    all('[data-filter]', section).forEach(button => button.addEventListener('click', () => selectFilter(section, button.dataset.filter)));
  });

  // Избранное сохраняет только идентификаторы в этом браузере / Saved product IDs stay on this device.
  const savedKey = 'artstudio.saved.v1';
  function getSaved() {
    try {
      const stored = JSON.parse(localStorage.getItem(savedKey) || '[]');
      return new Set(stored.filter(id => productIDs.includes(id)));
    } catch { return new Set(); }
  }
  let saved = getSaved();
  const tray = one('#toolbox');
  const nav = one('#navigation');
  const tools = all('[data-panel]');
  const badge = one('.saved-count');
  const closeControl = `<button class="icon-key" data-dismiss type="button" aria-label="Закрыть">${icon('close')}</button>`;
  let activePanel = '';
  function drawSaved() {
    badge.textContent = saved.size;
    badge.hidden = saved.size === 0;
    all('.save').forEach(button => {
      const id = button.dataset.save;
      button.setAttribute('aria-pressed', String(saved.has(id)));
      const _gkItem = products[id] || (window.GK_PRODUCTS || []).find(x => x.slug === id);
      const _gkName = _gkItem ? (_gkItem.name || _gkItem.title) : id;
      button.setAttribute('aria-label', `${saved.has(id) ? 'Убрать из избранного' : 'Добавить в избранное'} «${_gkName}»`);
    });
    if (activePanel === 'saved') {
      const content = saved.size ? Array.from(saved).map(id => productLink(id, true)).join('') :
        '<p class="panel-hint">Здесь будут ваши наборы. Нажмите на сердечко на обложке, чтобы сохранить понравившийся PDF.</p><a class="text-link" href="./index.html#catalog">Смотреть каталог ' + icon('right') + '</a>';
      one('.panel-body', tray).innerHTML = content;
    }
  }
  function toggleSaved(id) {
    if (saved.has(id)) saved.delete(id); else saved.add(id);
    try { localStorage.setItem(savedKey, JSON.stringify(Array.from(saved))); } catch { /* Работает и без хранилища / Private browsing fallback */ }
    drawSaved();
  }
  function productLink(id, removable = false) {
    const gk = (window.GK_PRODUCTS || []).find(x => x.slug === id);
    if (gk) {
      return `<div class="panel-item"><a href="./products/${gk.slug}.html" data-result="${id}"><img src="./${gk.images[0]}" alt=""><span>${gk.title}<small>${gk.pages} · ${gk.price} ₽</small></span></a>${removable ? `<button class="icon-key remove-saved" type="button" data-save="${id}" aria-label="Убрать «${gk.title}» из избранного">${icon('heart')}</button>` : ''}</div>`;
    }
    const basePfx = _gkRoot();
    const liveList = Array.isArray(window.GK_PRODUCTS) ? window.GK_PRODUCTS : [];
    const live = liveList.find(x => x.slug === id);
    if (live) {
      const rawImg = (Array.isArray(live.images) && live.images[0]) || live.cover_img || 'assets/images/paint.webp';
      const imgSrc = /^https?:/.test(rawImg) ? rawImg : basePfx + rawImg.replace(/^[./]+/, '');
      const kind = live.category || live.badge || 'PDF-набор';
      const priceTxt = live.price ? `${live.price} ₽` : 'PDF';
      return `<div class="panel-item"><a href="${basePfx}products/${live.slug}.html"><img src="${imgSrc}" alt=""><span>${live.title}<small>${kind} · ${priceTxt}</small></span></a>${removable ? `<button class="icon-key remove-saved" type="button" data-save="${id}" aria-label="Убрать «${live.title}» из избранного">${icon('heart')}</button>` : ''}</div>`;
    }
    const p = products[id];
    if (!p) return '';
    return `<div class="panel-item"><a href="${basePfx}catalog.html"><img src="${picture(id)}" alt=""><span>${p.name}<small>${p.kind}</small></span></a>${removable ? `<button class="icon-key remove-saved" type="button" data-save="${id}" aria-label="Убрать «${p.name}» из избранного">${icon('heart')}</button>` : ''}</div>`;
  }
  const _basePfx = _gkRoot();
  function _ensureSearchData(cb) {
    let pending = 0;
    const done = () => { if (--pending <= 0 && cb) cb(); };
    const loadOne = (globalKey, file) => {
      if (Array.isArray(window[globalKey])) return;
      pending++;
      const el = document.createElement('script');
      el.src = _basePfx + file;
      el.onload = done;
      el.onerror = done;
      document.head.appendChild(el);
    };
    loadOne('GK_PRODUCTS', 'products.js');
    loadOne('GK_ARTICLES', 'articles_data.js');
    if (pending === 0 && cb) cb();
  }
  function search(value) {
    const bodyEl = one('.panel-body', tray);
    if (!bodyEl) return;
    if (!Array.isArray(window.GK_PRODUCTS) || !Array.isArray(window.GK_ARTICLES)) {
      _ensureSearchData(() => {
        if (activePanel === 'search') search(one('input', tray)?.value ?? value);
      });
    }
    const normalize = text => String(text || '').toLowerCase().replaceAll('ё', 'е').replaceAll('-', ' ');
    const q = value.trim();
    const words = q ? normalize(q).split(/\s+/) : [];
    const matches = text => words.every(word => normalize(text).includes(word));
    const liveProds = Array.isArray(window.GK_PRODUCTS) ? window.GK_PRODUCTS : [];
    const foundProds = q
      ? liveProds.filter(p => matches([p.title, p.category, p.badge, p.short_desc, p.audience, 'PDF А4 набор'].join(' ')))
      : liveProds.slice(0, 6);
    const liveArts = Array.isArray(window.GK_ARTICLES) ? window.GK_ARTICLES : [];
    const foundArts = q
      ? liveArts.filter(a => matches([a.title, a.category, a.short_desc, 'статья'].join(' ')))
      : [];
    let output = foundProds.map(p => productLink(p.slug)).join('');
    output += foundArts.map(a => {
      const rawImg = a.cover_img || 'assets/images/paint.webp';
      const imgSrc = /^https?:/.test(rawImg) ? rawImg : _basePfx + rawImg.replace(/^[./]+/, '');
      return `<div class="panel-item"><a href="${_basePfx}articles/${a.slug}.html"><img src="${imgSrc}" alt=""><span>${a.title}<small>Статья · ${a.category || 'Блог'}</small></span></a></div>`;
    }).join('');
    bodyEl.innerHTML = output || '<p class="panel-hint">Ничего не нашлось. Попробуйте «цветы», «маяк» или «планшет».</p>';
  }
  function setPanel(name, restore = false) {
    const previous = activePanel;
    activePanel = name;
    tools.forEach(button => {
      const open = button.dataset.panel === name;
      button.setAttribute('aria-expanded', String(open));
      if (button.dataset.panel === 'menu') one('use', button).setAttribute('href', open ? '#i-close' : '#i-menu');
      if (restore && button.dataset.panel === previous) button.focus({preventScroll:true});
    });
    nav.classList.toggle('is-open', name === 'menu');
    if (name === 'menu') one('a', nav).focus({preventScroll:true});
    tray.hidden = !name || name === 'menu';
    if (tray.hidden) { tray.replaceChildren(); return; }
    const isSearch = name === 'search';
    tray.innerHTML = `<div class="panel-heading"><h2>${isSearch ? 'Поиск' : 'Избранное'}</h2>${closeControl}</div>${isSearch ? '<input type="search" aria-label="Искать наборы и статьи" placeholder="Искать наборы и статьи…">' : ''}<div class="panel-body" aria-live="polite"></div>`;
    if (isSearch) {
      const input = one('input', tray);
      input.addEventListener('input', () => search(input.value));
      input.addEventListener('keydown', e => {
        if (e.key !== 'Enter' || e.isComposing) return;
        e.preventDefault();
        one('.panel-item a', tray)?.click();
      });
      search('');
      input.focus({preventScroll:true});
    } else drawSaved();
  }
  drawSaved();
  window.addEventListener('storage', e => { if (e.key === savedKey) { saved = getSaved(); drawSaved(); } });
  window.addEventListener('pageshow', e => { if (e.persisted) { saved = getSaved(); drawSaved(); } });
  document.addEventListener('keydown', e => { if (activePanel && e.key === 'Escape') setPanel('', true); });
  document.addEventListener('focusin', e => { if (activePanel && !e.target.closest('.site-header')) setPanel(''); });

  // Окно предпросмотра / Native dialog with three actual sample pages and an optional enlarged view.
  const sheet = document.createElement('dialog');
  sheet.className = 'sheet';
  sheet.setAttribute('aria-labelledby','sheet-heading');
  document.body.append(sheet);
  let currentKit = '';
  let pageNumber = 0;
  let openingHash = false;
  function showSheet(content, mode = '') {
    sheet.className = ('sheet ' + mode).trim();
    sheet.innerHTML = `<div class="sheet-inner"><button type="button" class="sheet-close icon-key" data-close aria-label="Закрыть">${icon('close')}</button>${content}</div>`;
    if (!sheet.open) sheet.showModal();
    sheet.scrollTop = 0;
    one('.sheet-close', sheet).focus({preventScroll:true});
  }
  function samplePages() {
    return currentKit === 'bonus' ? bonusPages : [1,2,3].map(number => `${currentKit}-${number}`);
  }
  function preview(id) {
    currentKit = id;
    const product = products[id];
    const images = samplePages().map((src, i) => `<button type="button" data-zoom="${i}" aria-label="Увеличить страницу ${i + 1}"><img src="./assets/pages/${src}.webp" width="893" height="1263" alt="${product.name}, страница ${i + 1}">${icon('zoom')}</button>`).join('');
    showSheet(`<p class="category">${product.kind}</p><h2 id="sheet-heading">${product.name}</h2><p class="sheet-note">${product.desc}</p><div class="page-strip">${images}</div><div class="preview-foot"><span>30 страниц • PDF А4</span></div>`);
    const buy = one(`#p-${id} [data-buy]`).cloneNode(true);
    buy.textContent = 'Купить PDF · 390 ₽';
    one('.preview-foot', sheet).append(buy);
  }
  function enlarge(index) {
    const pages = samplePages();
    pageNumber = (index + pages.length) % pages.length;
    const title = currentKit === 'bonus' ? 'Бесплатный набор' : products[currentKit].name;
    if (!sheet.classList.contains('zoomed') || !sheet.open) {
      showSheet(`<p id="sheet-heading" class="zoom-caption">${title}</p><img class="zoom-img" alt=""><div class="zoom-controls"><button class="icon-key" type="button" data-turn="-1" aria-label="Предыдущая страница">${icon('left')}</button><span aria-live="polite"></span><button class="icon-key" type="button" data-turn="1" aria-label="Следующая страница">${icon('right')}</button></div>${currentKit === 'bonus' ? '' : '<button type="button" class="zoom-return" data-overview>Все страницы</button>'}`, 'zoomed');
    }
    one('.zoom-img', sheet).src = `./assets/pages/${pages[pageNumber]}.webp`;
    one('.zoom-img', sheet).alt = title + ', страница ' + (pageNumber + 1);
    one('.zoom-controls span', sheet).textContent = `${pageNumber + 1} из ${pages.length}`;
  }
  function paymentNotice(id) {
    showSheet(`<p class="category">${products[id].name} · 390 ₽</p><h2 id="sheet-heading">Оплата пока недоступна</h2><p class="sheet-note">Касса ещё не подключена. А пока можно бесплатно скачать три страницы этого набора и попробовать их в деле.</p>${download(id, 'Скачать 3 страницы')}`, 'payment');
  }
  sheet.addEventListener('click', event => {
    if (event.target === sheet || event.target.closest('[data-close]')) sheet.close();
    const target = event.target.closest('button');
    if (!target) return;
    if (target.hasAttribute('data-zoom')) enlarge(Number(target.dataset.zoom));
    if (target.hasAttribute('data-turn')) enlarge(pageNumber + Number(target.dataset.turn));
    if (target.hasAttribute('data-overview')) preview(currentKit);
  });
  sheet.addEventListener('keydown', event => {
    if (!sheet.classList.contains('zoomed')) return;
    if (event.key === 'ArrowRight') enlarge(pageNumber + 1);
    if (event.key === 'ArrowLeft') enlarge(pageNumber - 1);
  });
  // На телефоне можно перелистывать увеличенные страницы свайпом / Swipe across a page to turn it.
  let touchStart;
  sheet.addEventListener('touchstart', event => {
    touchStart = event.target.matches('.zoom-img') && event.touches.length === 1 ? event.touches[0] : null;
  }, { passive: true });
  sheet.addEventListener('touchend', event => {
    if (!touchStart || !sheet.open) return;
    const dx = event.changedTouches[0].clientX - touchStart.clientX;
    const dy = event.changedTouches[0].clientY - touchStart.clientY;
    if (Math.abs(dx) > 45 && Math.abs(dx) > 1.6 * Math.abs(dy)) enlarge(pageNumber + (dx < 0 ? 1 : -1));
    touchStart = null;
  }, { passive: true });
  sheet.addEventListener('close', () => {
    sheet.replaceChildren();
    if (openingHash && location.hash.startsWith('#p-')) history.replaceState(null, '', '#catalog');
    openingHash = false;
  });
  function openResult(id) {
    const card = one('#p-' + id);
    if (!card) {
      if (location.hash.startsWith('#p-')) history.replaceState(null, '', '#catalog');
      return;
    }
    const catalog = one('#catalog');
    if (catalog) selectFilter(catalog, 'all');
    card.scrollIntoView({block:'center', behavior:'instant'});
    one('.cover-link', card)?.focus({preventScroll:true});
    preview(id);
  }
  if (one('#catalog') && location.hash.startsWith('#p-')) {
    openingHash = true;
    openResult(location.hash.slice(3));
  }
  document.addEventListener('click', event => {
    const target = event.target.closest('button, a');
    if (target?.hasAttribute('data-panel')) {
      const name = target.dataset.panel;
      setPanel(name === activePanel ? '' : name);
      return;
    }
    if (target?.hasAttribute('data-save')) {
      toggleSaved(target.dataset.save);
      return;
    }
    if (activePanel && (target?.matches('[data-dismiss], a') || !event.target.closest('.toolbox, .top-nav'))) setPanel('', Boolean(target?.matches('[data-dismiss]')));
    if (!target) return;
    if (target.hasAttribute('data-result') && one('#catalog')) {
      event.preventDefault();
      openResult(target.dataset.result);
    }
    if (target.hasAttribute('data-preview')) preview(target.dataset.preview);
    if (target.hasAttribute('data-bonus-page')) {
      currentKit = 'bonus';
      enlarge(Number(target.dataset.bonusPage));
    }
    // Настоящая ссылка открывается как обычно / Never intercept a configured payment link.
    if (target.hasAttribute('data-buy') && target.getAttribute('href') === '#payment') {
      event.preventDefault();
      paymentNotice(target.dataset.buy);
    }
  });

  // ФОРМЫ / FORMS. Local validation only. No email, collection, storage or simulated delivery.
  all('.signup-form').forEach(form => {
    const email = one('[type=email]', form);
    const consent = one('[type=checkbox]', form);
    const error = one('.form-error', form);
    const status = one('.confirmation', form.parentElement);
    function warn(input, message) {
      input.setAttribute('aria-invalid','true');
      error.textContent = message;
      error.hidden = false;
      input.focus();
    }
    form.addEventListener('input', event => { error.hidden = true; event.target.removeAttribute('aria-invalid'); });
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (!email.validity.valid || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())) return warn(email, 'Укажите email в формате name@example.com.');
      if (!consent.checked) return warn(consent, 'Чтобы продолжить, отметьте согласие на получение писем.');
      form.reset();
      form.hidden = true;
      status.innerHTML = `<strong>${icon('check')}Спасибо! Страницы готовы</strong><p>Скачайте PDF прямо здесь. Отправка писем пока не подключена, а ваш адрес мы не сохраняем.</p>${download(form.dataset.file, 'Скачать PDF')}`;
      status.hidden = false;
      status.focus({preventScroll:true});
      status.scrollIntoView({block:'nearest'});
    });
  });

  // Плашка внизу. «Хорошо» запоминается на год, крестик — до конца сеанса.
  // Only the banner preference is stored in the cookie. No analytics or tracking.
  function hideNotice() {
    try { return document.cookie.split('; ').includes('artstudio_cookie=ok') || sessionStorage.getItem('artstudio.dismissed'); }
    catch { return false; }
  }
  if (!hideNotice()) {
    const notice = document.createElement('aside');
    notice.className = 'cookie-note';
    notice.setAttribute('aria-label','Уведомление о cookie');
    notice.innerHTML = `${icon('cookie')}<span>Мы используем файлы cookie</span><button class="agree" type="button">Хорошо</button><button class="icon-key" type="button" aria-label="Закрыть уведомление">${icon('close')}</button>`;
    notice.addEventListener('click', event => {
      const button = event.target.closest('button');
      if (!button) return;
      try {
        if (button.classList.contains('agree')) document.cookie = 'artstudio_cookie=ok; Max-Age=31536000; SameSite=Lax';
        sessionStorage.setItem('artstudio.dismissed', '1');
      } catch { /* The banner can always be closed, even if browser storage is disabled. */ }
      notice.remove();
    });
    document.body.append(notice);
    window.addEventListener('pageshow', () => { if (hideNotice()) notice.remove(); });
  }
})();


// GK_SAFE_NAV_FALLBACK
document.addEventListener('DOMContentLoaded', () => {
  const nav = document.querySelector('#navigation');
  const tray = document.querySelector('#toolbox');
  const menuBtn = document.querySelector('[data-panel="menu"]');
  if (menuBtn && nav && !menuBtn.dataset.gkBound) {
    menuBtn.dataset.gkBound = '1';
    menuBtn.addEventListener('click', (e) => {
      e.stopImmediatePropagation();
      const willOpen = !nav.classList.contains('is-open');
      nav.classList.toggle('is-open', willOpen);
      menuBtn.setAttribute('aria-expanded', String(willOpen));
      const useEl = menuBtn.querySelector('use');
      if (useEl) useEl.setAttribute('href', willOpen ? '#i-close' : '#i-menu');
      if (tray && willOpen) { tray.hidden = true; }
    }, true);
  }
});


// === YOOKASSA CHECKOUT MODAL ===
(function() {
  const KASSA_API = 'https://script.google.com/macros/s/AKfycbxqdFIzO6-sQly4tDzEdrRaRBXTKb6HYUf5jxVxjsV8iO4gtd_TUC-iUugXWIuPG_ulzQ/exec';
  if (document.getElementById('gk-pay-modal')) return;

  const modal = document.createElement('div');
  modal.id = 'gk-pay-modal';
  modal.style.cssText = 'display:none;position:fixed;inset:0;background:rgba(35,31,29,0.65);backdrop-filter:blur(4px);z-index:10050;align-items:center;justify-content:center;padding:16px;';
  modal.innerHTML = `
    <div style="background:#FAF7F2;border:1px solid #E5DACB;border-radius:24px;max-width:420px;width:100%;padding:28px 24px;position:relative;box-shadow:0 20px 50px rgba(0,0,0,0.2);">
      <button type="button" id="gk-pay-close" aria-label="Закрыть" style="position:absolute;top:14px;right:14px;width:34px;height:34px;border-radius:50%;border:none;background:#EFE8DF;color:#231F1D;font-size:18px;cursor:pointer;">✕</button>
      <p style="font-size:11px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#B86B4B;margin:0 0 6px;">МГНОВЕННАЯ ДОСТАВКА PDF</p>
      <h3 id="gk-pay-title" style="font-family:'Playfair Display',Georgia,serif;font-size:24px;margin:0 0 8px;color:#231F1D;">Оформление набора</h3>
      <p id="gk-pay-price" style="font-size:18px;font-weight:700;color:#C86D51;margin:0 0 16px;"></p>
      <form id="gk-pay-form" style="display:flex;flex-direction:column;gap:12px;">
        <input type="email" id="gk-pay-email" placeholder="Введите ваш email для получения PDF" required style="width:100%;padding:14px 16px;border-radius:14px;border:1.5px solid #D9CEC0;background:#fff;font-size:15px;color:#231F1D;box-sizing:border-box;">
        <input type="text" id="gk-pay-promo" placeholder="Промокод (если есть)" autocomplete="off" style="width:100%;padding:12px 16px;border-radius:14px;border:1px solid #D9CEC0;background:#fff;font-size:14px;color:#231F1D;box-sizing:border-box;text-transform:uppercase;">
        <p id="gk-pay-promo-hint" style="display:none;font-size:12px;color:#2E6F40;margin:-4px 0 0;"></p>
        <label style="display:flex;gap:8px;align-items:flex-start;font-size:12px;color:#5C544D;line-height:1.4;cursor:pointer;">
          <input type="checkbox" required style="margin-top:2px;accent-color:#C86D51;">
          <span>Согласен с условиями <a href="/oferta.html" target="_blank" style="color:#C86D51;">Публичной оферты</a> и <a href="/privacy.html" target="_blank" style="color:#C86D51;">Политикой конфиденциальности</a></span>
        </label>
      <label style="display:flex;gap:8px;align-items:flex-start;font-size:12px;color:#5C544D;line-height:1.4;cursor:pointer;">
        <input type="checkbox" id="gk-pay-marketing" style="margin-top:2px;accent-color:#C86D51;">
        <span>Согласен получать письма о новых раскрасках, акциях и скидках АртСтудии Gerkilop</span>
      </label>
        <button type="submit" id="gk-pay-submit" style="width:100%;padding:15px 20px;border-radius:14px;border:none;background:#C86D51;color:#fff;font-weight:700;font-size:16px;cursor:pointer;">Перейти к оплате в ЮKassa →</button>
        <p id="gk-pay-err" style="display:none;color:#B9382C;font-size:13px;margin:0;text-align:center;"></p>
      </form>
      <p style="font-size:12px;color:#8A817A;margin:12px 0 0;text-align:center;">Чек и ссылка на скачивание PDF придут на указанную почту сразу после оплаты.</p>
    </div>
  `;
  document.body.appendChild(modal);

  let currentSlug = '';
  document.getElementById('gk-pay-close').onclick = () => { modal.style.display = 'none'; };
  modal.onclick = (e) => { if (e.target === modal) modal.style.display = 'none'; };

  document.addEventListener('click', (e) => {
    const btn = e.target.closest('a.primary, a.gk-btn-buy, a.gk-p-buy, a.gk-terracotta-btn');
    if (!btn) return;
    const txt = (btn.textContent || '').trim();
    if (!txt.includes('Купить')) return;

    let slug = '';
    const href = btn.getAttribute('href') || '';
    const m = href.match(/products\/([a-z0-9-]+)\.html/i);
    if (m) slug = m[1];
    if (!slug) {
      const pm = window.location.pathname.match(/products\/([a-z0-9-]+)\.html/i);
      if (pm) slug = pm[1];
    }
    if (!slug) return;

    e.preventDefault();
    currentSlug = slug;
    const prod = (window.GK_PRODUCTS || []).find(x => x.slug === slug);
    document.getElementById('gk-pay-title').textContent = prod ? prod.title : 'PDF-набор';
    const updatePromoPreview = () => {
      const priceEl = document.getElementById('gk-pay-price');
      const promoEl = document.getElementById('gk-pay-promo');
      const hintEl = document.getElementById('gk-pay-promo-hint');
      if (!prod) {
        priceEl.textContent = '';
        if (hintEl) hintEl.style.display = 'none';
        return;
      }
      const base = Number(prod.price) || 0;
      const code = (promoEl ? promoEl.value : '').trim().toUpperCase();
      if (code === 'FIRST50' && base >= 35) {
        const disc = Math.max(1, Math.round(base * 0.5));
        priceEl.textContent = 'К оплате: ' + disc + ' ₽ (вместо ' + base + ' ₽)';
        if (hintEl) {
          hintEl.style.color = '#2E6F40';
          hintEl.textContent = 'Скидка 50% применится для нового email без прошлых заказов.';
          hintEl.style.display = 'block';
        }
      } else {
        priceEl.textContent = 'К оплате: ' + base + ' ₽';
        if (hintEl) {
          if (code === 'FIRST50' && base < 35) {
            hintEl.style.color = '#B85D43';
            hintEl.textContent = 'Этот промокод действует на наборы от 35 ₽.';
            hintEl.style.display = 'block';
          } else {
            hintEl.style.display = 'none';
          }
        }
      }
    };
    const promoInput = document.getElementById('gk-pay-promo');
    if (promoInput) {
      const urlPromo = new URLSearchParams(window.location.search).get('promo') || '';
      if (urlPromo) promoInput.value = urlPromo.toUpperCase();
      promoInput.oninput = updatePromoPreview;
    }
    updatePromoPreview();
    document.getElementById('gk-pay-err').style.display = 'none';
    modal.style.display = 'flex';
    setTimeout(() => document.getElementById('gk-pay-email').focus(), 50);
  });

  document.getElementById('gk-pay-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('gk-pay-email').value.trim();
    const submitBtn = document.getElementById('gk-pay-submit');
    const errBox = document.getElementById('gk-pay-err');
    errBox.style.display = 'none';
    submitBtn.disabled = true;
    submitBtn.textContent = 'Создаём платёж...';

    try {
      const resp = await fetch(KASSA_API, {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain;charset=utf-8' },
        body: JSON.stringify({ action: 'create_payment', slug: currentSlug, email: email, marketing_consent: document.getElementById('gk-pay-marketing')?.checked || false, promo: (document.getElementById('gk-pay-promo')?.value || '').trim().toUpperCase() })
      });
      const data = await resp.json();
      if (data.confirmation_url) {
        const enteredPromo = (document.getElementById('gk-pay-promo')?.value || '').trim();
        const warnKey = enteredPromo.toUpperCase() + '|' + email.toLowerCase();
        if (enteredPromo && data.discount_applied === false && data.promo_note && submitBtn.dataset.confirmedPromoWarn !== warnKey) {
          const hintEl = document.getElementById('gk-pay-promo-hint');
          const priceEl = document.getElementById('gk-pay-price');
          if (hintEl) {
            hintEl.style.color = '#B85D43';
            hintEl.textContent = data.promo_note + '. Нажмите кнопку ещё раз, чтобы оплатить без скидки.';
            hintEl.style.display = 'block';
          }
          if (priceEl && data.amount) {
            priceEl.textContent = 'К оплате: ' + String(data.amount).replace(/\.00$/, '') + ' ₽';
          }
          submitBtn.dataset.confirmedPromoWarn = warnKey;
          submitBtn.disabled = false;
          submitBtn.textContent = 'Продолжить без скидки →';
          return;
        }
        window.location.href = data.confirmation_url;
      } else {
        throw new Error(data.error || 'Не удалось создать ссылку на оплату');
      }
    } catch (err) {
      errBox.textContent = 'Ошибка: ' + err.message + '. Напишите в @Gerkilop_bot, если проблема повторится.';
      errBox.style.display = 'block';
      submitBtn.disabled = false;
      submitBtn.textContent = 'Перейти к оплате в ЮKassa →';
    }
  });
})();
