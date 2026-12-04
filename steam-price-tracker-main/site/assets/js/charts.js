/* Steam Tracker — Chart.js initialisation only. */
(function () {
  'use strict';
  if (typeof Chart === 'undefined') return;

  var C = {
    text: '#c7d5e0', muted: '#8f98a0', accent: '#66c0f4',
    green: '#beee11', grid: 'rgba(61, 90, 114, 0.35)', card: '#16202d', border: '#3d5a72'
  };

  Chart.defaults.color = C.muted;
  Chart.defaults.font.family = 'system-ui, "Segoe UI", Roboto, Arial, sans-serif';
  Chart.defaults.borderColor = C.grid;

  function readJson(id) {
    var node = document.getElementById(id);
    if (!node) return null;
    try { return JSON.parse(node.textContent); } catch (e) { return null; }
  }

  function money(v) { return '$' + Number(v).toFixed(2); }

  var tooltip = {
    backgroundColor: C.card, borderColor: C.border, borderWidth: 1,
    titleColor: C.text, bodyColor: C.text, padding: 10, displayColors: false
  };

  function initPriceHistory() {
    var el = document.getElementById('priceHistoryChart');
    if (!el) return;
    var data = readJson('chart-data');
    if (!data || !data.labels) return;

    var datasets = [{
      label: 'Цена', data: data.prices, borderColor: C.accent, borderWidth: 2,
      backgroundColor: 'rgba(102, 192, 244, 0.12)', fill: true,
      stepped: true, pointRadius: 0, pointHoverRadius: 4
    }];
    if (data.target !== null && data.target !== undefined) {
      datasets.push({
        label: 'Цель', data: data.labels.map(function () { return data.target; }),
        borderColor: C.green, borderWidth: 1.5, borderDash: [6, 4],
        pointRadius: 0, pointHoverRadius: 0, fill: false
      });
    }

    new Chart(el, {
      type: 'line',
      data: { labels: data.labels, datasets: datasets },
      options: {
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: Object.assign({}, tooltip, {
            callbacks: { label: function (ctx) { return ctx.dataset.label + ': ' + money(ctx.parsed.y); } }
          })
        },
        scales: {
          x: { grid: { color: C.grid }, ticks: { color: C.muted, maxTicksLimit: 10 } },
          y: { grid: { color: C.grid }, ticks: { color: C.muted, callback: money }, beginAtZero: true }
        }
      }
    });
  }

  function initTopDiscounts() {
    var el = document.getElementById('topDiscountsChart');
    if (!el) return;
    var data = readJson('top-discounts-data');
    if (!data || !data.labels) return;

    new Chart(el, {
      type: 'bar',
      data: {
        labels: data.labels,
        datasets: [{ data: data.discounts, backgroundColor: '#4c6b22', borderColor: C.green, borderWidth: 1, borderRadius: 2 }]
      },
      options: {
        indexAxis: 'y',
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: Object.assign({}, tooltip, {
            callbacks: { label: function (ctx) { return 'Скидка: -' + ctx.parsed.x + '%'; } }
          })
        },
        scales: {
          x: { max: 100, grid: { color: C.grid }, ticks: { color: C.muted, callback: function (v) { return v + '%'; } } },
          y: { grid: { display: false }, ticks: { color: C.text } }
        }
      }
    });
  }

  initPriceHistory();
  initTopDiscounts();
})();
