# Steam Tracker — Django porting guide

## Marker legend (HTML comments in every page)
| Marker | Meaning |
|---|---|
| `<!-- BASE: header START/END -->`, `<!-- BASE: messages … -->`, `<!-- BASE: footer … -->` | Goes into `templates/base.html` (byte-identical in all 7 files) |
| `<!-- BLOCK content START/END -->` | `{% block content %}…{% endblock %}` |
| `<!-- BLOCK scripts START/END -->` | `{% block scripts %}…{% endblock %}` |
| `<!-- FOR x in y -->` … `<!-- ENDFOR -->` | Loop around ONE example item; delete items marked `<!-- REPEAT (mock) -->` |
| `<!-- VAR: expr -->` | Replace the mock value right before it with `{{ expr }}` |
| `<!-- URL: name args -->` | Replace the preceding/enclosing `href`/`action` with `{% url 'name' args %}` |
| `<!-- CSRF: … -->` | Put `{% csrf_token %}` there |
| `<!-- IF … --> / <!-- ELSE (…) --> / <!-- ENDIF -->` | `{% if %}/{% else %}/{% endif %}`; the alternative state is commented out below |

## Files → templates
| Static file | Django template |
|---|---|
| catalog.html | templates/tracker/catalog.html |
| game.html | templates/tracker/game_detail.html |
| watchlist.html | templates/tracker/watchlist.html |
| notifications.html | templates/tracker/notifications.html |
| profile.html | templates/tracker/profile.html |
| login.html | templates/registration/login.html |
| register.html | templates/registration/register.html |

`base.html` = everything from `<!DOCTYPE html>` to `<main …>` (head, BASE header, BASE messages) + `</main>`, BASE footer, Bootstrap bundle, `{% block scripts %}`. `<title>` becomes `{% block title %}{% endblock %} — Steam Tracker`.
Active nav link: add `aria-current="page"` when `request.resolver_match.url_name` matches (left out of the static files to keep the header identical).

## Links → URL names
| href in static files | Django |
|---|---|
| catalog.html (+ `?page=`, `?genre=`) | `{% url 'catalog' %}` |
| game.html | `{% url 'game_detail' game.appid %}` |
| watchlist.html | `{% url 'watchlist' %}` |
| notifications.html | `{% url 'notifications' %}` |
| profile.html | `{% url 'profile' %}` |
| login.html | `{% url 'login' %}` |
| "Выход" | `{% url 'logout' %}` (POST form with csrf in Django 5) |
| register.html | `{% url 'register' %}` |
| watch form action on game.html / save in watchlist | `{% url 'watch_add' game.appid %}` |
| trash form / "Убрать из избранного" | `{% url 'watch_remove' game.appid %}` |

## Mock values → DTL
| Mock | DTL |
|---|---|
| `demo` (navbar) | `{{ user.username }}` |
| `Найдено: 150` | `{{ page_obj.paginator.count }}` |
| cover URL | `{{ game.header_image }}` |
| `ELDEN RING` | `{{ game.name }}` |
| `RPG, Экшен` | `{{ game.genres }}` (or loop) |
| `-40%` | `-{{ game.discount_percent }}%` |
| `$59.99` (struck) | `${{ game.initial_price }}` |
| `$35.99` | `${{ game.final_price }}` |
| `Обновлено: 02.12.2026 14:30` | `{{ game.updated_at|date:"d.m.Y H:i" }}` |
| `$29.99 / $59.99 / avg` | `{{ stats.min }} / {{ stats.max }} / {{ stats.avg }}` |
| target `19.99` | `{{ item.target_price }}` |
| `+12%` | `{{ item.deviation_percent }}` |
| `Цель достигнута` | `{% if item.target_reached %}` |
| `25.10.2026` | `{{ item.created_at|date:"d.m.Y" }}` |
| notification price/target/status | `{{ n.price }}`, `{{ n.target_price }}`, `{{ n.get_status_display }}` |
| `5 игр`, `12` sent | `{{ watch_count }}`, `{{ sent_count }}` |
| Telegram link | `{{ telegram_link }}` |
| `© 2026` | `{% now "Y" %}` |
| "Целевая цена обновлена" | `{{ message }}` in `{% for message in messages %}` |

## Static assets
| File | Django location |
|---|---|
| assets/css/app.css | static/tracker/css/app.css → `{% static 'tracker/css/app.css' %}` |
| assets/js/charts.js | static/tracker/js/charts.js |
| assets/img/placeholder.svg | static/tracker/img/placeholder.svg (also update every `onerror`) |
| Bootstrap 5.3.3, Bootstrap Icons 1.11.3, Chart.js 4.4.1 | stay on CDN (jsDelivr) |

## Chart JSON contracts
Product detail — `{{ chart|json_script:"chart-data" }}`:
```json
{"labels": ["03.09", "04.09", "..."], "prices": [59.99, 59.99, "..."], "target": 19.99, "synthetic_until": "2026-12-01"}
```
`labels` and `prices` have the same length; `target` may be `null` (no target line).

Catalog — `{{ top_discounts|json_script:"top-discounts-data" }}`:
```json
{"labels": ["Ведьмак 3: Дикая Охота", "..."], "discounts": [80, 75, "..."]}
```
Max 10 items, discounts are integers 0–100.

## Conversion checklist
1. Copy `assets/*` into `static/tracker/` and add `{% load static %}`.
2. Create `base.html` from the BASE regions of any page; add `{% block title %}`, `{% block content %}`, `{% block scripts %}`.
3. In base, wrap the user menu in `{% if user.is_authenticated %}` and uncomment the logged-out variant in `{% else %}`.
4. Replace the messages example with a `{% for message in messages %}` loop.
5. For each page, keep only the BLOCK content / BLOCK scripts regions and `{% extends "base.html" %}`.
6. Turn every `FOR` marker into a loop, keep one item, delete `REPEAT (mock)` items.
7. Replace every `VAR` mock value with its expression and every `URL` href/action with `{% url %}`.
8. Add `{% csrf_token %}` at every `CSRF` marker.
9. Convert `IF/ELSE` markers; uncomment the alternative states (empty, unavailable, tracked, linked, errors).
10. Replace the hardcoded `<script type="application/json">` tags with `json_script`, then check both charts render.
