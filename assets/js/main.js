(function () {
  'use strict';

  var toggle = document.getElementById('lang-toggle');

  // Static language URLs are authoritative and work without JavaScript.
  // Retain the legacy button path for visitors with an older cached page.
  if (!toggle || toggle.tagName === 'A') return;
  var translations = [
    { selector: '[data-ar]', property: 'textContent', dataKey: 'ar' },
    { selector: '[data-ar-alt]', attribute: 'alt', dataKey: 'arAlt' },
    { selector: '[data-ar-label]', attribute: 'aria-label', dataKey: 'arLabel' },
    { selector: '[data-ar-title]', attribute: 'title', dataKey: 'arTitle' },
    { selector: '[data-ar-content]', attribute: 'content', dataKey: 'arContent' }
  ].flatMap(function (translation) {
    return Array.from(document.querySelectorAll(translation.selector), function (element) {
      return {
        element: element,
        property: translation.property,
        attribute: translation.attribute,
        english: translation.attribute ? element.getAttribute(translation.attribute) : element[translation.property],
        arabic: element.dataset[translation.dataKey]
      };
    });
  });
  var badges = Array.from(document.querySelectorAll('.js-play-badge'), function (image) {
    return { image: image, english: image.getAttribute('src'), arabic: image.dataset.arSrc };
  });
  var isArabic = false;

  // Language switching still works when the browser blocks local storage.
  try {
    isArabic = localStorage.getItem('site-lang') === 'ar';
  } catch (error) {
    // The English page remains the default in a storage-restricted browser.
  }

  function applyLanguage() {
    document.documentElement.lang = isArabic ? 'ar' : 'en';
    document.documentElement.dir = isArabic ? 'rtl' : 'ltr';
    translations.forEach(function (translation) {
      var value = isArabic ? translation.arabic : translation.english;
      if (translation.attribute) {
        translation.element.setAttribute(translation.attribute, value);
      } else {
        translation.element[translation.property] = value;
      }
    });
    badges.forEach(function (badge) {
      badge.image.setAttribute('src', isArabic ? badge.arabic : badge.english);
    });
    toggle.textContent = isArabic ? 'English' : 'عربي';
    toggle.lang = isArabic ? 'en' : 'ar';
    toggle.setAttribute('aria-label', isArabic ? 'Switch to English' : 'التبديل إلى العربية');
  }

  toggle.addEventListener('click', function () {
    isArabic = !isArabic;
    try {
      localStorage.setItem('site-lang', isArabic ? 'ar' : 'en');
    } catch (error) {
      // Keep the selected language for this visit even if it cannot be saved.
    }
    applyLanguage();
  });

  applyLanguage();
})();
