/**
 * Shaveri Widget Loader
 * Minimal script to bootstrap the full widget.
 */
(function () {
    if (window.__shaveriWidgetLoaded) return;
    window.__shaveriWidgetLoaded = true;

    var config = window.ShaveriConfig || {};
    if (!config.widgetId) {
        console.error('ShaveriWidget: widgetId required');
        return;
    }

    var script = document.createElement('script');
    script.src = (config.apiBase || 'https://shaveri.ai') + '/widget/shaveri-widget.js';
    script.async = true;
    document.body.appendChild(script);
})();
