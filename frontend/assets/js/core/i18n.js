/**
 * Internationalization module (English / Urdu).
 */
const i18n = {
    currentLang: localStorage.getItem('lang') || 'en',
    strings: {},

    async init() {
        await this.loadLanguage(this.currentLang);
        this.applyTranslations();
    },

    async loadLanguage(lang) {
        try {
            const response = await fetch(`/assets/i18n/${lang}.json`);
            this.strings = await response.json();
            this.currentLang = lang;
            localStorage.setItem('lang', lang);

            // Set document direction for Urdu
            document.documentElement.dir = lang === 'ur' ? 'rtl' : 'ltr';
            document.documentElement.lang = lang;
        } catch (e) {
            console.error('i18n load failed:', e);
        }
    },

    t(key) {
        return this.strings[key] || key;
    },

    applyTranslations() {
        document.querySelectorAll('[data-i18n]').forEach(el => {
            const key = el.getAttribute('data-i18n');
            if (this.strings[key]) {
                el.textContent = this.strings[key];
            }
        });
        document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
            const key = el.getAttribute('data-i18n-placeholder');
            if (this.strings[key]) {
                el.placeholder = this.strings[key];
            }
        });
    },

    async toggle() {
        const newLang = this.currentLang === 'en' ? 'ur' : 'en';
        await this.loadLanguage(newLang);
        this.applyTranslations();
    }
};
