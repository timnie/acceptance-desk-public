import { messages } from './messages.js';

const defaultLanguage = 'zh-CN';
const languages = new Set([defaultLanguage, 'zh-TW', 'en']);
const attributes = ['aria-label', 'placeholder', 'title'];
const excludedText = 'script, style, textarea, [contenteditable=true], .cm-content, [translate=no]';
const manuscriptText = '.ad-sent, .wb-txt, .wb-g';
const manuscriptLabels = '.ad-empty, .ad-gap, .wb-void, .wb-m';
const excludedAttributes = 'script, style, [translate=no]';
const chinese = /[\u3400-\u9fff]/;
const exact = new Map();
const patterns = [];

function escapeRegExp(text) {
    return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

for (const [source, traditional, english] of messages) {
    const translations = { 'zh-TW': traditional, en: english };
    if (!source.includes('{')) {
        exact.set(source, translations);
        continue;
    }
    const tokens = source.split(/(\{\w+\})/);
    const names = [];
    const pattern = tokens.map(token => {
        if (!token.startsWith('{')) return escapeRegExp(token);
        const name = token.slice(1, -1);
        names.push(name);
        return name.startsWith('n') ? '([0-9][0-9,]*)' : '(.+?)';
    }).join('');
    patterns.push({ regex: new RegExp('^' + pattern + '$', 's'), names, translations });
}

const preference = document.querySelector('meta[name=workbench-language]')?.content;
let language = languages.has(preference) ? preference : defaultLanguage;

function translate(text, depth = 0) {
    if (language === defaultLanguage || !chinese.test(text)) return text;
    const source = text.trim();
    const preserveWhitespace = translated => text.replace(source, () => translated);
    const direct = exact.get(source)?.[language];
    if (direct) return preserveWhitespace(direct);
    if (depth === 0 && source.includes('；')) {
        const parts = source.split('；');
        const translatedParts = parts.map(part => translate(part, 1));
        if (translatedParts.some((part, i) => part !== parts[i])) {
            return preserveWhitespace(translatedParts.join(language === 'en' ? '; ' : '；'));
        }
    }
    for (const { regex, names, translations } of patterns) {
        const match = regex.exec(source);
        if (!match) continue;
        const values = new Map(names.map((name, index) => [name, match[index + 1]]));
        const translated = translations[language].replace(/\{(\w+)\}/g, (_, name) => {
            const value = values.get(name);
            return name.startsWith('label') && depth < 3 ? translate(value, depth + 1) : value;
        });
        return preserveWhitespace(translated);
    }
    return text;
}

const originalText = new WeakMap();
const originalAttributes = new WeakMap();

function localizeValue(previous, current) {
    const source = previous?.rendered === current ? previous.source : current;
    return { source, rendered: translate(source) };
}

function localizeText(node) {
    if (!node.parentElement || node.parentElement.closest(excludedText)) return;
    if (node.parentElement.closest(manuscriptText) && !node.parentElement.closest(manuscriptLabels)) return;
    const current = node.data;
    if (!originalText.has(node) && !chinese.test(current)) return;
    const localized = localizeValue(originalText.get(node), current);
    originalText.set(node, localized);
    if (localized.rendered !== current) node.data = localized.rendered;
}

function localizeElement(element) {
    if (element.closest(excludedAttributes)) return;
    if (element.matches('button[data-wb-language]')) {
        element.setAttribute('aria-pressed', String(element.dataset.wbLanguage === language));
        return;
    }
    const previous = originalAttributes.get(element) ?? new Map();
    for (const name of attributes) {
        const current = element.getAttribute(name);
        if (current === null) {
            previous.delete(name);
            continue;
        }
        if (!previous.has(name) && !chinese.test(current)) continue;
        const localized = localizeValue(previous.get(name), current);
        previous.set(name, localized);
        if (localized.rendered !== current) element.setAttribute(name, localized.rendered);
    }
    if (previous.size) originalAttributes.set(element, previous);
}

function localizeTree(root) {
    if (root.nodeType === Node.TEXT_NODE) {
        localizeText(root);
        return;
    }
    if (root.nodeType !== Node.ELEMENT_NODE || root.closest(excludedAttributes)) return;
    localizeElement(root);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
            return node.nodeType === Node.ELEMENT_NODE && node.matches(excludedAttributes)
                ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
        },
    });
    while (walker.nextNode()) {
        const node = walker.currentNode;
        if (node.nodeType === Node.TEXT_NODE) localizeText(node);
        else localizeElement(node);
    }
}

const observer = new MutationObserver(records => {
    for (const record of records) {
        if (record.type === 'characterData') localizeText(record.target);
        if (record.type === 'attributes') {
            if (record.attributeName === 'lang' && record.target === document.documentElement) {
                // Quasar sets its initial language when the app mounts.
                setDocumentLanguage();
            } else {
                localizeElement(record.target);
            }
        }
        for (const node of record.addedNodes) localizeTree(node);
    }
});

function setDocumentLanguage() {
    if (document.documentElement.lang !== language) document.documentElement.lang = language;
}

function applyLanguage() {
    setDocumentLanguage();
    localizeTree(document.head.querySelector('title') ?? document.head);
    localizeTree(document.body);
}

document.addEventListener('click', event => {
    const button = event.target.closest('button[data-wb-language]');
    if (!button || !languages.has(button.dataset.wbLanguage)) return;
    language = button.dataset.wbLanguage;
    (button.closest('[data-wb-interface]') ?? document.querySelector('[data-wb-interface]'))?.dispatchEvent(
        new CustomEvent('workbench-language', { detail: language })
    );
    applyLanguage();
});

// NiceGUI adds and updates controls asynchronously, including dialogs teleported outside the workbench.
observer.observe(document.documentElement, {
    subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: [...attributes, 'lang'],
});
applyLanguage();
