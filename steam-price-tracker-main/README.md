# Steam Price Tracker

ROLE
You are a senior frontend designer and markup engineer. You produce clean, hand-readable static HTML that a junior developer will manually convert into Django templates. Readability and portability matter more than cleverness.

HARD TECHNICAL CONSTRAINTS (non-negotiable, repeat-check before finishing)
- Deliver a MULTI-PAGE STATIC website: plain .html files, one custom .css file, one small .js file.
- FORBIDDEN: React, JSX/TSX, Vue, Svelte, Next.js, TanStack, TypeScript, Tailwind CSS, shadcn/ui, Radix, Supabase, any backend, any database, any auth logic, any npm dependency, any bundler/build step, any SPA router.
- If the project scaffold contains React/Vite/Tailwind files, IGNORE them completely and create the static files described below at the project root. The .html files are the only deliverable I will use. Do not convert my pages into components.
- Allowed libraries, via CDN only: Bootstrap 5.3 CSS + Bootstrap bundle JS, Bootstrap Icons, Chart.js 4 (UMD build). Nothing else. No jQuery, no Alpine, no GSAP.
- Every page must render correctly when opened directly from the filesystem by double-click (file:// protocol). No module imports, no fetch() of local files, no build required.
- All navigation between pages must be real relative <a href="..."> links to the other .html files.
- Custom CSS: a single assets/css/app.css, max ~300 lines, CSS variables in :root, custom classes prefixed "st-". Prefer Bootstrap utility classes over custom CSS. No !important chains, no SCSS, no inline <style> blocks.
- Custom JS: a single assets/js/charts.js, max ~120 lines, vanilla ES5/ES6, only Chart.js initialization. Each initializer must guard against a missing canvas (if (!el) return;). Bootstrap's own bundle handles collapse/dropdown/alerts. No other JS files, no inline event handlers except image onerror fallback.
- No external web fonts (use a system font stack) so the site works offline apart from images.

FILES TO PRODUCE
catalog.html (home page), game.html, watchlist.html, notifications.html, login.html, register.html, profile.html
assets/css/app.css
assets/js/charts.js
assets/img/placeholder.svg (dark 460x215 game-cover placeholder)
PORTING.md

DESIGN SYSTEM — "dark Steam" look
Mood: the Steam store desktop client. Calm, dense, functional, slightly industrial. NOT neon, NOT glassmorphism, NOT purple gradients, NOT rounded-pill bubbly UI.
Palette (use as CSS variables):
--st-bg: #1b2838 (page background)
--st-nav: #171a21 (top navbar)
--st-panel: #2a475e (panel headers, section headers)
--st-card: #16202d (cards, tables, inputs)
--st-border: #3d5a72 (hairline borders, 1px)
--st-text: #c7d5e0 (body text)
--st-muted: #8f98a0 (secondary text)
--st-accent: #66c0f4 (links, primary buttons, focus ring)
--st-green: #beee11 (discount percent text, final price highlight)
--st-green-bg: #4c6b22 (discount badge background)
--st-danger: #e05c5c (errors, destructive actions)
Typography: system-ui / "Segoe UI" / Roboto / Arial. Body 15px, line-height 1.5. Page titles 24-28px, section titles 18px, small meta 12-13px uppercase with letter-spacing for labels like "PRICE HISTORY".
Shape: border-radius 4px (cards 6px max), 1px borders, subtle top-to-bottom gradient on section headers, soft shadow on hover only.
Buttons: Steam-like — primary is a blue gradient (#66c0f4 to #417a9b) with light text; secondary is transparent with a 1px --st-border outline.
Discount badge: rectangle, --st-green-bg background, --st-green bold text, e.g. "-50%".
Price block pattern everywhere: old price struck through in --st-muted, then final price in --st-text or --st-green, discount badge to the left.
Accessibility: WCAG AA contrast on dark background, visible :focus-visible outline in --st-accent, real <label for> on every input, alt text on every image, aria-current on the active nav link, semantic landmarks (header/nav/main/footer).
Responsive: must look correct at 360px, 768px, 1200px, 1920px. Card grid: 1 / 2 / 3 / 4 columns. Navbar collapses into a burger below lg. Tables get a horizontal-scroll wrapper on small screens.
Language: ALL visible UI text in RUSSIAN. Currency is USD, formatted like $19.99. Dates like 02.12.2026.

SHARED LAYOUT (must be byte-identical in all 7 pages so I can extract it into base.html)
- Top navbar (--st-nav): brand "Steam Tracker" with a Bootstrap icon; links: Каталог, Избранное, Уведомления; right side: username "demo" with a dropdown (Профиль, Выход) AND, commented out right next to it, the logged-out variant (Вход, Регистрация) so I can switch states in Django.
- Optional dismissible success alert slot under the navbar (Django messages) — show one example on watchlist.html only.
- Main container: max-width 1320px, generous vertical rhythm.
- Footer: muted line "Учебный проект. Данные Steam. Часть истории цен — демонстрационные данные." plus current year.

MOCK DATA (realistic, no lorem ipsum)
Use 12 real games with real Steam cover images: https://cdn.cloudflare.steamstatic.com/steam/apps/<APPID>/header.jpg
APPIDs: 730, 570, 1245620, 1091500, 271590, 1174180, 292030, 252490, 413150, 105600, 367520, 892970.
Russian names, plausible USD prices, discounts between 10% and 80%, genres in Russian (Экшен, RPG, Инди, Приключения, Стратегия, Симулятор). Every <img> gets onerror="this.src='assets/img/placeholder.svg'".
Include deliberately: one game with NO discount (badge absent), one game marked "Нет в продаже" (unavailable state), one game whose target price is already reached.

PAGE SPECIFICATIONS

1) catalog.html — home / game catalog
- Page header "Каталог скидок" + result counter "Найдено: 150 игр".
- Collapsible panel "Топ-10 скидок сегодня" (Bootstrap collapse, COLLAPSED by default, toggle button in the panel header). Inside: a horizontal bar chart, canvas id="topDiscountsChart", wrapper div with position:relative and height:320px.
- Filter bar as a single GET form (method="get", action="catalog.html") in one responsive row: text input name="q" placeholder="Поиск по названию"; select name="genre" (Все жанры + 6 Russian genres); checkbox name="only_discount" label "Только со скидкой"; select name="sort" with options "-discount_percent" (По скидке), "final_price" (Сначала дешёвые), "-final_price" (Сначала дорогие), "name" (По названию); submit button "Применить" and a secondary link "Сбросить".
- Card grid: cover image (ratio 460:215), game title (link to game.html), genres line in --st-muted, price block with discount badge, and a small outline button with a bell icon "Следить". Whole card is a link target except the button. Hover: 1px accent border + slight lift.
- Pagination: Bootstrap pagination with prev/next and page numbers, hrefs preserving query params (e.g. catalog.html?page=2&only_discount=1).
- Include an EMPTY STATE variant as an HTML comment block at the bottom of the file: icon + "Ничего не найдено" + "Сбросить фильтры" button.

2) game.html — game detail
- Breadcrumb: Каталог / жанр / название.
- Two-column layout (8/4 on lg, stacked on mobile). Left: large cover, H1 title, genre badges, 2-3 sentences of Russian description, outline button "Открыть в Steam" (href to store.steampowered.com/app/1245620, target=_blank).
- Right price panel: discount badge, old price, final price, line "Обновлено: 02.12.2026 14:30", Watchlist form: label "Целевая цена ($)", number input name="target_price" step="0.01", primary button "Следить за ценой", helper text "Пришлём уведомление в Telegram, когда цена станет ниже цели". Directly below, as an HTML comment, the ALREADY-TRACKED variant: "В избранном. Цель: $19.99" + outline button "Убрать из избранного".
- Also include, as an HTML comment, the UNAVAILABLE variant of the price panel: grey badge "Нет в продаже", no price, disabled watch button.
- Stats strip: 4 small tiles — Минимум за 90 дней, Максимум, Средняя, Текущая скидка.
- Chart card: header "История цены", period buttons 30 / 60 / 90 дней (plain links with ?days=30 etc., active state on 90), canvas id="priceHistoryChart" inside a wrapper with position:relative; height:340px, and a muted caption "История до 01.12.2026 — демонстрационные данные".
- Chart data must be embedded exactly like Django's json_script output, so I can swap it 1:1: <script id="chart-data" type="application/json">{"labels":["03.09","04.09", ...],"prices":[59.99,59.99,...],"target":19.99,"synthetic_until":"2026-12-01"}</script> Provide ~90 label/price points with 2-3 realistic sale dips. charts.js reads it via JSON.parse(document.getElementById('chart-data').textContent).
- Line chart: accent-colored line, subtle area fill, horizontal dashed green line for the target price, dark grid (#3d5a72 at low opacity), ticks in --st-muted, tooltips showing "$X.XX" and the date, legend hidden, maintainAspectRatio:false.

3) watchlist.html — my watchlist
- Header "Избранное" + counter "5 игр" + one dismissible success alert example ("Целевая цена обновлена").
- Responsive table (custom dark styling, not default table-dark): columns — cover thumb 80px, Название (link), Текущая цена (with discount badge), Целевая цена (inline number input name="target_price" + small save icon-button, wrapped in its own POST form), Отклонение (e.g. "+12%" muted / "-5%" green), Статус (badge "Цель достигнута" green vs "Ждём снижения" muted), Добавлено (date), and a trash icon-button in a POST form.
- Show 5 rows including one "Цель достигнута".
- Empty state variant included as an HTML comment: "Список пуст" + button "Перейти в каталог".

4) notifications.html — notification history
- Header "История уведомлений" + counter.
- List-group or table rows: date+time, game thumb + name (link), "Цена: $19.99" and "Цель: $24.99", status badge (Отправлено / Ожидает / Ошибка), Telegram icon. 6 mock rows with mixed statuses.
- Pagination + empty state variant as an HTML comment.

5) login.html and 6) register.html
- Centered card, max-width 420px, brand above it.
- login: inputs name="username" and name="password", primary submit "Войти", link "Нет аккаунта? Регистрация".
Используйте код с осторожностью.
• register: inputs name="username", name="password1", name="password2", submit "Создать аккаунт", link "Уже есть аккаунт? Войти".
• Show error states: one non-field error alert ("Неверное имя пользователя или пароль") on login.html, and one field-level invalid-feedback under password2 on register.html. Use Bootstrap is-invalid + invalid-feedback, plus a muted help text under password1.
• No "forgot password", no social login, no remember-me.
7. profile.html
• Two-column: left card "Аккаунт" (username demo, email, "Дата регистрации: 01.12.2026", two stat tiles: игр в избранном 5, уведомлений отправлено 12).
• Right card "Telegram-уведомления", TWO states, both present in the file: a) NOT LINKED (visible by default): status badge "Не привязан", a 3-step numbered instruction in Russian, a big primary button "Привязать Telegram" with a Telegram icon (href="t.me", target=_blank), an input-group showing the same link with a "Копировать" outline button (Bootstrap-only, no JS needed), and a POST form button "Сгенерировать новый токен". b) LINKED (as an HTML comment right below): green badge "Привязан: @demo_user", chat id, "Привязано: 01.12.2026 18:40", outline danger button "Отвязать".
DJANGO PORTING MARKERS (very important)
Wrap and annotate regions with HTML comments so my conversion is mechanical. In every page:
... 
around the page-specific main content, and  ... 
around page-specific script tags.
Mark repeated items with a comment naming the loop, e.g.  before ONE example card and  after it.
Mark every dynamic value with a comment naming the variable right where the hardcoded mock value sits, e.g. , , , .
Mark every form with  immediately after the opening  tag.
Mark conditional states with  style comments.
Do NOT put actual {{ }} or {% %} tags in the HTML — the pages must stay visually clean and render mock data. Comments only.
PORTING.md
Write a short mapping document containing:
• table: static file -> Django template path (templates/tracker/catalog.html, game_detail.html, watchlist.html, notifications.html, profile.html, templates/registration/login.html, register.html) and which parts go into templates/base.html;
• table: every link href -> Django url name (catalog, game_detail, watchlist, notifications, profile, login, logout, register, watch_add, watch_remove);
• table: mock value -> DTL expression;
• list of the CSS/JS assets and where they belong in Django static/;
• the exact JSON contract for both charts;
• a 10-step conversion checklist.
ACCEPTANCE CHECKLIST (verify yourself before you answer)
1. Seven .html files open by double-click and look styled, with working navigation between them.
2. Zero React/Tailwind/shadcn/TypeScript in the files I listed. grep for "className", "tailwind", "import React" returns nothing in them.
3. Navbar and footer markup is identical across all 7 files.
4. Both charts render with dark theme and correct data from the embedded JSON script tags.
5. All required states exist (empty, unavailable, error, linked/not-linked, tracked/not-tracked).
6. Layout is intact at 360px width.
7. PORTING.md exists and covers all 7 pages.
FINAL REMINDER
Static HTML + Bootstrap 5 CDN only. No React, no Tailwind, no build step, no backend, no extra pages or features beyond the spec (no cart, no reviews, no theme toggle, no language switcher, no animations beyond hover transitions). If you feel tempted to "improve" the architecture — don't. I am porting this by hand into Django.

This project was built with [Lovable](https://lovable.dev).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/663dbeab-0db5-46a4-8ab0-4cee0846dc6b).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
