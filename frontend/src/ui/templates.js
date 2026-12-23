import {
  renderFormattedBody,
  richEditorMarkup,
} from './rich-text.js';

const format = (number) => new Intl.NumberFormat('ru-RU').format(number);
// 1,2 тыс. вместо 1 234 — счётчик в углу карточки остаётся коротким.
const formatCompact = (number) =>
  new Intl.NumberFormat('ru-RU', { notation: 'compact', maximumFractionDigits: 1 }).format(number);
const LIST_DESCRIPTION_MAX_LENGTH = 235;

const escapeHtml = (value) =>
  String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');

const truncateDescription = (value, maxLength = LIST_DESCRIPTION_MAX_LENGTH) => {
  const text = String(value ?? '').trim();
  if (text.length <= maxLength) {
    return text;
  }
  return `${text.slice(0, maxLength).trimEnd()}...`;
};

const userProfileHref = (uid) =>
  uid ? `#/users/${escapeHtml(uid)}` : '';

// Naive datetime из API — UTC без суффикса зоны.
const parseApiDate = (value) => {
  let raw = String(value);
  const hasZone = /[zZ]|[+-]\d{2}:?\d{2}$/.test(raw);
  if (
    /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(raw) &&
    !hasZone
  ) {
    raw = `${raw.replace(' ', 'T')}Z`;
  }
  const date = new Date(raw);
  return Number.isNaN(date.getTime()) ? null : date;
};

const timeAgo = (value) => {
  const date = value ? parseApiDate(value) : null;
  if (!date) {
    return '';
  }
  const minutes = Math.floor((Date.now() - date.getTime()) / 60000);
  if (minutes < 1) {
    return 'только что';
  }
  if (minutes < 60) {
    return `${minutes} мин назад`;
  }
  const hours = Math.floor(minutes / 60);
  if (hours < 24) {
    return `${hours} ч назад`;
  }
  const days = Math.floor(hours / 24);
  if (days === 1) {
    return 'вчера';
  }
  if (days < 7) {
    return `${days} дн. назад`;
  }
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'short',
    ...(days > 300 ? { year: 'numeric' } : {}),
    timeZone: 'Europe/Moscow',
  }).format(date);
};

const svgIcon = (body) =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;

const MARK_ICONS = {
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  bubble: '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1.1-4.6A8 8 0 1 1 21 12z"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  eyeOff: '<path d="M3 3l18 18M10.6 5.1A10 10 0 0 1 12 5c6 0 10 7 10 7a17 17 0 0 1-3.2 3.9M6.6 6.6C3.9 8.4 2 12 2 12s4 7 10 7c1.9 0 3.6-.6 5-1.5"/>',
  pin: '<path d="M12 17v5M8 3h8l-1 6 3 4H6l3-4z"/>',
};

const POST_ICONS = {
  reply: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 6 6v5"/>',
  quote: '<path d="M10 11H6a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v6a5 5 0 0 1-4 5"/><path d="M19 11h-4a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v6a5 5 0 0 1-4 5"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
};

// Стабильный оттенок по uid: один человек — один цвет во всех списках и ветках.
export const avatarHue = (uid) => {
  let hash = 0;
  for (const ch of String(uid ?? '')) {
    hash = (hash * 31 + ch.codePointAt(0)) >>> 0;
  }
  return hash % 360;
};

const avatarTint = (uid) => (uid ? ` avatar--tint" style="--avatar-h:${avatarHue(uid)}` : '');

// Аватар человека: картинка как есть, инициалы — в цвете по uid.
const personAvatar = ({ uid, initials, avatarUrl }, extraClass = '') =>
  avatarUrl
    ? `<img class="avatar avatar--image${extraClass}" src="${escapeHtml(avatarUrl)}" alt="">`
    : `<span class="avatar${extraClass}${avatarTint(uid)}">${escapeHtml(initials || '?')}</span>`;

// Русское склонение: plural(5, ['ответ', 'ответа', 'ответов']) → 'ответов'.
export const plural = (count, [one, few, many]) => {
  const n10 = count % 10;
  const n100 = count % 100;
  if (n10 === 1 && n100 !== 11) {
    return one;
  }
  if (n10 >= 2 && n10 <= 4 && (n100 < 12 || n100 > 14)) {
    return few;
  }
  return many;
};

const repliesWord = (count) => plural(count, ['ответ', 'ответа', 'ответов']);

export const repliesToggleLabel = (count, expanded = false) =>
  `${expanded ? 'Скрыть ' : ''}${count} ${repliesWord(count)}`;

const CHEVRON = '<path d="m6 9 6 6 6-6"/>';

// Содержимое кнопки «N ответов»: стопка аватаров, подпись (её меняет main.js), стрелка.
export const repliesToggleInner = (authors, count, expanded = false) => {
  const stack = (authors || []).slice(0, 3)
    .map((a) => personAvatar(a, ' avatar--mini'))
    .join('');
  return `${stack ? `<span class="avatar-stack" aria-hidden="true">${stack}</span>` : ''}<span data-toggle-label>${repliesToggleLabel(count, expanded)}</span><span class="replies-toggle__chevron">${svgIcon(CHEVRON)}</span>`;
};

const postAction = (action, icon, label) =>
  `<button type="button" class="post-action" data-action="${action}" aria-label="${label}" title="${label}">${svgIcon(POST_ICONS[icon])}</button>`;

// Адрес, по которому main.js откроет тему на нужной странице и прокрутит к сообщению.
export const postLinkHash = ({ topicId, postId, page = 1, parentId = null, repliesPage = 1 }) => {
  const params = new URLSearchParams({ post: String(postId) });
  if (page > 1) {
    params.set('page', String(page));
  }
  if (parentId) {
    params.set('parent', String(parentId));
    if (repliesPage > 1) {
      params.set('rpage', String(repliesPage));
    }
  }
  return `#/topic/${topicId}?${params.toString()}`;
};

// Порядок = приоритет: на метке показывается только первое состояние.
const MARK_BADGES = [
  ['isClosed', 'lock', 'закрыта, только чтение'],
  ['isRestricted', 'eyeOff', 'скрыта, видят только допущенные'],
  ['isPinned', 'pin', 'закреплена'],
];

const ACTIVITY_LEVELS = new Set(['fresh', 'warm', 'quiet']);

// Метка строки: форма — что это, цвет — активность, значок в углу — особое состояние.
// Уровень активности считает бэкенд по порогам FORUM_ACTIVITY_*_DAYS из .env.
function markIcon(item) {
  const asTopic = item.isTopic || (item.isCategory && item.topics === 1);
  const createdAt = item.lastPost?.createdAt;
  const created = createdAt ? parseApiDate(createdAt) : null;
  const activity = ACTIVITY_LEVELS.has(item.lastPost?.activity)
    ? item.lastPost.activity
    : 'quiet';
  const badge = MARK_BADGES.find(([flag]) => item[flag]);
  let kind = 'Раздел';
  if (item.isTopic) {
    kind = 'Тема';
  } else if (item.isCategory) {
    kind = asTopic ? 'Категория с одной темой' : 'Категория';
  }
  const label = escapeHtml([
    kind,
    badge?.[2],
    created ? `активность: ${timeAgo(createdAt)}` : 'сообщений пока нет',
  ].filter(Boolean).join(' · '));
  const badgeHtml = badge
    ? `<span class="forum-icon__badge">${svgIcon(MARK_ICONS[badge[1]])}</span>`
    : '';
  return `<span class="forum-icon forum-icon--${activity}" role="img" title="${label}" aria-label="${label}">${svgIcon(MARK_ICONS[asTopic ? 'bubble' : 'folder'])}${badgeHtml}</span>`;
}

const initialsOf = (name) =>
  String(name ?? '')
    .split(/\s+/)
    .filter((word) => /^[\p{L}\p{N}]/u.test(word))
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join('') || '?';

const formatProfileDate = (value) => {
  if (!value) {
    return '—';
  }
  const date = parseApiDate(value);
  if (!date) {
    return String(value);
  }
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Moscow',
  }).format(date);
};

function topicRow(item) {
  const href = item.isTopic
    ? `#/topic/${item.id}`
    : item.isCategory
      ? `#/forum/${item.id}`
      : `#/section/${item.id}`;
  const showStats = item.isTopic || item.isCategory;
  const lastPostHref = item.lastPost?.topicId
    ? `#/topic/${item.lastPost.topicId}`
    : href;
  const authorUid = item.lastPost?.authorUid;
  const authorName = escapeHtml(item.lastPost?.author || '—');
  const authorHtml = authorUid
    ? `<a class="user-link" href="${userProfileHref(authorUid)}">${authorName}</a>`
    : `<b>${authorName}</b>`;
  const description = truncateDescription(item.description || '');
  const absoluteTime = escapeHtml(item.lastPost?.time || '');
  const ago = timeAgo(item.lastPost?.createdAt);
  const timeHtml = ago
    ? `<time datetime="${escapeHtml(item.lastPost.createdAt)}" title="${absoluteTime}">${ago}</time>`
    : absoluteTime;
  return `<article class="topic-row">
    <div class="topic-row__info">${markIcon(item)}<div>
      <a class="topic-row__title" href="${href}">${escapeHtml(item.title)}</a>
      ${
        description
          ? `<p>${escapeHtml(description)}</p>`
          : ''
      }
    </div></div>
    ${
      showStats
        ? `<dl class="topic-row__stat">${
          // Категория с одной темой открывается сразу темой — показываем её просмотры.
          item.isCategory && item.topics === 1
            ? `<dt>Просмотры</dt><dd>${format(item.views ?? 0)}</dd>`
            : `<dt>Темы</dt><dd>${format(item.topics)}</dd>`
        }</dl>
    <dl class="topic-row__stat"><dt>Сообщения</dt><dd>${format(item.posts)}</dd></dl>
    ${
      item.isTopic
        ? `<dl class="topic-row__stat topic-row__stat--views"><dt>Просмотры</dt><dd>${format(item.views)}</dd></dl>`
        : ''
    }
    <div class="last-post">
      <span class="topic-row__avatar${avatarTint(item.lastPost?.authorUid)}" aria-hidden="true">${escapeHtml(initialsOf(item.lastPost?.author))}</span>
      <div class="last-post__text">
        <span class="sr-only">Последнее сообщение:</span>
        <a href="${lastPostHref}">${escapeHtml(item.lastPost?.title || '—')}</a>
        <p>${authorHtml}${timeHtml ? ` · ${timeHtml}` : ''}</p>
      </div>
    </div>`
        : '<div class="topic-row__spacer"></div>'
    }
  </article>`;
}

function newCategoryFormMarkup(sectionId) {
  return `<form
      class="compose new-category-form"
      data-new-category-form
      data-section-id="${sectionId}"
    >
      <label class="compose__field">
        <span class="compose__label">Название категории</span>
        <input
          type="text"
          name="title"
          required
          maxlength="200"
          placeholder="Название категории"
        >
      </label>
      <div class="compose__field">
        <span class="compose__label">Описание</span>
        ${richEditorMarkup({
          name: 'description',
          placeholder: 'Краткое описание категории…',
          minRows: 3,
        })}
      </div>
      <label class="acl-toggle">
        <input
          type="checkbox"
          name="is_restricted"
          data-new-category-restricted
        >
        <span>Скрытая категория</span>
      </label>
      <div
        class="acl-create"
        data-new-category-acl
        hidden
      >
        <label>
          <span>Допустить пользователей</span>
          <input
            type="search"
            data-new-category-search
            placeholder="Начните вводить имя или выберите из списка…"
            autocomplete="off"
          >
        </label>
        <div
          class="acl-panel__results"
          data-new-category-results
        ></div>
        <p class="acl-panel__members-label">Добавлены:</p>
        <ul
          class="acl-panel__members"
          data-new-category-members
        ></ul>
      </div>
      <div class="compose__actions">
        <button class="button" type="submit">
          Создать категорию
        </button>
        <button
          class="button button--soft"
          type="button"
          data-action="cancel-new-category"
        >Отмена</button>
      </div>
      <p class="compose__error" data-error hidden></p>
    </form>`;
}

function titleEditIconMarkup(action) {
  return `<button
      type="button"
      class="button button--icon"
      data-action="${action}"
      aria-label="Изменить название"
      title="Изменить название"
    >
      <svg
        class="button__icon"
        viewBox="0 0 24 24"
        width="16"
        height="16"
        aria-hidden="true"
        focusable="false"
      >
        <path
          fill="currentColor"
          d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zm18-11.5a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75L21 5.75z"
        />
      </svg>
    </button>`;
}

function titleEditFormMarkup({
  formAttr,
  label,
  value,
  submitAction,
  cancelAction,
}) {
  return `<form
      class="title-edit"
      ${formAttr}
      hidden
    >
      <label class="title-edit__field">
        <span class="title-edit__label">${escapeHtml(label)}</span>
        <input
          class="title-edit__input"
          type="text"
          name="title"
          required
          maxlength="200"
          value="${escapeHtml(value)}"
        >
      </label>
      <div class="title-edit__actions">
        <button
          class="button"
          type="button"
          data-action="${submitAction}"
        >Сохранить</button>
        <button
          class="button button--soft"
          type="button"
          data-action="${cancelAction}"
        >Отмена</button>
      </div>
      <p class="compose__error" data-error hidden></p>
    </form>`;
}

function sectionPositionControlsMarkup(section) {
  const transferLabel = section.isTopic
    ? 'В обычные'
    : 'В специальные';
  const transferTarget = section.isTopic ? '0' : '1';
  return `<form
      class="section-position-form"
      data-section-position-form
      data-section-id="${section.id}"
    >
      <label class="section-position-form__field">
        <span>Позиция</span>
        <input
          type="number"
          name="position"
          min="1"
          step="1"
          required
          value="${Number(section.position) || 1}"
        >
      </label>
      <button class="button button--soft" type="submit">
        Сохранить
      </button>
      <button
        type="button"
        class="button button--soft"
        data-action="transfer-section"
        data-section-id="${section.id}"
        data-is-topic="${transferTarget}"
      >${transferLabel}</button>
      <p class="compose__error" data-error hidden></p>
    </form>`;
}

function sectionAdminToolsMarkup(section, { showPosition = false } = {}) {
  const positionControls = showPosition
    ? sectionPositionControlsMarkup(section)
    : '';
  return `<div class="section-admin-toolbar">
      <div class="section-admin-toolbar__manage">
        ${positionControls}
      </div>
      <div class="section-admin-toolbar__spacer" aria-hidden="true"></div>
      <div class="section-admin-toolbar__spacer" aria-hidden="true"></div>
      <div class="section-admin-toolbar__action">
        <button
          type="button"
          class="button"
          data-action="open-new-category"
        >Новая категория</button>
      </div>
    </div>
    ${newCategoryFormMarkup(section.id)}`;
}

function newSectionFormMarkup() {
  return `<form
      class="compose new-section-form"
      data-new-section-form
    >
      <label class="compose__field">
        <span class="compose__label">Название раздела</span>
        <input
          type="text"
          name="title"
          required
          maxlength="200"
          placeholder="Название раздела"
        >
      </label>
      <label class="acl-toggle">
        <input
          type="checkbox"
          name="is_topic"
        >
        <span>Специальный раздел</span>
      </label>
      <div class="compose__actions">
        <button class="button" type="submit">
          Создать раздел
        </button>
        <button
          class="button button--soft"
          type="button"
          data-action="cancel-new-section"
        >Отмена</button>
      </div>
      <p class="compose__error" data-error hidden></p>
    </form>`;
}

function homeAdminToolsMarkup() {
  return `<div class="home-admin-toolbar">
      <button
        type="button"
        class="button"
        data-action="open-new-section"
      >Новый раздел</button>
    </div>
    ${newSectionFormMarkup()}`;
}

export const paginationTemplate = (
  {
    page,
    totalPages,
    total,
    prefix = 'roots',
  },
) => {
  if (totalPages <= 1) {
    return '';
  }
  return `<nav class="pagination" data-pagination="${prefix}" aria-label="Пагинация">
    <button type="button" class="pagination__btn" data-page-action="prev" ${page <= 1 ? 'disabled' : ''}>←</button>
    <span class="pagination__meta">Стр. ${page} из ${totalPages} · ${format(total)}</span>
    <label class="pagination__jump">
      <span>На стр.</span>
      <input type="number" min="1" max="${totalPages}" value="${page}" data-page-input>
    </label>
    <button type="button" class="pagination__btn" data-page-action="go">Перейти</button>
    <button type="button" class="pagination__btn" data-page-action="next" ${page >= totalPages ? 'disabled' : ''}>→</button>
  </nav>`;
};

export const postCardTemplate = (post, { depth = 0, topicAuthorUid = null } = {}) => {
  const isRoot = depth === 0;
  const isTopicAuthor = Boolean(topicAuthorUid) && post.authorUid === topicAuthorUid;
  const isStarter = isRoot && post.isTopicStarter;
  const profileHref = userProfileHref(post.authorUid);
  const quoteAuthor = escapeHtml(post.quotedPost?.author || '');
  const quoteAuthorHtml = post.quotedPost?.authorUid
    ? `<a class="post-quote__author user-link" href="${userProfileHref(post.quotedPost.authorUid)}">${quoteAuthor}</a>`
    : `<span class="post-quote__author">${quoteAuthor}</span>`;
  const quoteBlock = post.quotedPost
    ? `<div class="post-quote">
        ${quoteAuthorHtml}
        <a class="post-quote__text" href="${escapeHtml(post.quotedPost.jumpTarget)}" data-action="jump-quote" data-quote-id="${post.quotedPost.id}">${escapeHtml(post.quotedPost.bodySnippet)}</a>
      </div>`
    : '';
  const avatarInner = personAvatar({
    uid: post.authorUid,
    initials: post.initials,
    avatarUrl: post.avatarUrl,
  });
  const avatarHtml = profileHref
    ? `<a class="user-link user-link--avatar" href="${profileHref}" title="Профиль">${avatarInner}</a>`
    : avatarInner;
  const authorHtml = profileHref
    ? `<a class="user-link post__author" href="${profileHref}"><b>${escapeHtml(post.author)}</b></a>`
    : `<b class="post__author">${escapeHtml(post.author)}</b>`;
  const ago = timeAgo(post.createdAt);
  const timeHtml = ago
    ? `<time class="post__time" datetime="${escapeHtml(post.createdAt)}" title="${escapeHtml(post.date)}">${ago}</time>`
    : `<span class="post__time">${escapeHtml(post.date)}</span>`;
  return `<article class="post${isStarter ? ' post--starter' : ''}" id="post-${post.id}" data-post-id="${post.id}" data-depth="${depth}" data-is-root="${isRoot ? '1' : '0'}" data-replies-count="${post.repliesCount}" data-quoted-id="${post.quotedPost?.id || ''}" data-author-uid="${escapeHtml(post.authorUid || '')}">
    <div class="post__avatar">${avatarHtml}</div>
    <div class="post__body">
      <div class="post__meta">
        ${authorHtml}
        ${isTopicAuthor ? '<span class="post__badge">Автор темы</span>' : ''}
        ${timeHtml}
      </div>
      ${quoteBlock}
      <div class="post__text" data-post-text>${renderFormattedBody(post.body)}</div>
      <div class="post__actions">
        ${
          isRoot && post.repliesCount > 0
            ? `<button type="button" class="replies-toggle" data-action="toggle-replies" aria-expanded="false">${repliesToggleInner(post.replyAuthors, post.repliesCount)}</button>`
            : ''
        }
        <span class="post__tools">
          ${post.canEdit ? postAction('edit-post', 'edit', 'Редактировать') : ''}
          ${postAction('copy-post-link', 'link', 'Скопировать ссылку на сообщение')}
          ${postAction('quote-post', 'quote', 'Цитировать')}
          ${isRoot ? postAction('reply-to', 'reply', 'Ответить') : ''}
        </span>
      </div>
      ${
        isRoot
          ? `<div class="reply-form" data-reply-form hidden>
        <div class="quote-preview" data-quote-preview hidden></div>
        ${richEditorMarkup({
          name: 'body',
          placeholder: 'Ваш ответ…',
          minRows: 3,
        })}
        <div class="compose__actions">
          <button type="button" class="button" data-action="submit-reply">Отправить</button>
          <button type="button" class="button button--soft" data-action="cancel-reply">Отмена</button>
        </div>
        <p class="compose__error" data-error hidden></p>
      </div>`
          : ''
      }
      <div class="edit-form" data-edit-form hidden>
        <div class="quote-preview" data-quote-preview hidden></div>
        ${richEditorMarkup({
          name: 'body',
          placeholder: 'Редактировать сообщение…',
          initialHtml: post.body || '',
          minRows: 4,
        })}
        <div class="compose__actions">
          <button type="button" class="button" data-action="submit-edit">Сохранить</button>
          <button type="button" class="button button--soft" data-action="cancel-edit">Отмена</button>
        </div>
        <p class="compose__error" data-error hidden></p>
      </div>
      ${
        isRoot
          ? '<div class="replies" data-replies hidden></div>'
          : ''
      }
    </div>
  </article>`;
};

export const repliesBlockTemplate = (
  parentId,
  pageData,
  { depth = 1, topicAuthorUid = null } = {},
) => {
  const postsHtml = pageData.items
    .map((post) => postCardTemplate(post, { depth, topicAuthorUid }))
    .join('');
  return `
    <div class="replies__list">${postsHtml || '<p class="replies__empty">Пока нет ответов</p>'}</div>
    ${paginationTemplate({
      page: pageData.page,
      totalPages: pageData.totalPages,
      total: pageData.total,
      prefix: `replies-${parentId}`,
    })}
    <button type="button" class="replies__collapse" data-action="collapse-replies" data-parent-id="${parentId}">
      <span class="replies__collapse-icon">${svgIcon('<path d="m18 15-6-6-6 6"/>')}</span>${repliesToggleLabel(pageData.total, true)}
    </button>
  `;
};

// Тексты приветствия на главной странице
const HOME_WELCOME_TITLE = 'Добро пожаловать на форум';
const HOME_FORUM_NAME = 'Диагностика кармы';
const HOME_POPULAR_TITLE = 'Популярные темы';
const HOME_WELCOME_TEXT =
  'Мировоззренческий форум, посвящённый изучению и обсуждению теории и практики случайных событий и их связи между собой, болезней, религий и течений.';

const FEED_TABS = [
  ['home', '#/', 'Главная'],
  ['sections', '#/sections', 'Разделы'],
  ['active', '#/active', 'Активные'],
  ['participated', '#/participated', 'С моим участием'],
];

const feedTabs = (current, isAuthenticated) =>
  `<nav class="feed-tabs" aria-label="Лента форума">${FEED_TABS.filter(
    ([id]) => id !== 'participated' || isAuthenticated,
  )
    .map(
      ([id, href, label]) =>
        `<a href="${href}"${id === current ? ' aria-current="page"' : ''}>${label}</a>`,
    )
    .join('')}</nav>`;

// Карточка темы: название, описание, автор, начало первого сообщения, счётчики.
function topicCard(item) {
  const href = `#/topic/${item.id}`;
  const author = item.author;
  const authorHtml = author
    ? `<a class="topic-card__author" href="${userProfileHref(author.uid)}">${personAvatar(author, ' topic-card__avatar')}<span>${escapeHtml(author.name)}</span></a>`
    : '';
  const lastAt = item.lastPost?.createdAt;
  const ago = timeAgo(lastAt);
  const lastHtml = ago
    ? ` · последнее <time datetime="${escapeHtml(lastAt)}" title="${escapeHtml(formatProfileDate(lastAt))}">${ago}</time>`
    : '';
  const views = item.views ?? 0;
  const viewsLabel = `${format(views)} ${plural(views, ['просмотр', 'просмотра', 'просмотров'])}`;
  return `<article class="topic-card">
    <h3 class="topic-card__title"><a href="${href}">${escapeHtml(item.title)}</a>${restrictedBadge(item.isRestricted)}</h3>
    ${item.description ? `<p class="topic-card__description">${escapeHtml(item.description)}</p>` : ''}
    ${authorHtml}
    ${item.firstPost ? `<p class="topic-card__excerpt">${escapeHtml(item.firstPost)}</p>` : ''}
    <div class="topic-card__meta">
      <p class="topic-card__stat">${svgIcon('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>')}<span>${format(item.posts)} ${plural(item.posts, ['сообщение', 'сообщения', 'сообщений'])}${lastHtml}</span></p>
      <p class="topic-card__views" title="${viewsLabel}"><span class="sr-only">${viewsLabel}</span>${svgIcon('<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>')}<span aria-hidden="true">${formatCompact(item.views ?? 0)}</span></p>
    </div>
  </article>`;
}

const topicCards = (items, emptyText) =>
  items.length
    ? `<div class="topic-cards">${items.map(topicCard).join('')}</div>`
    : `<p class="replies__empty topic-cards__empty">${emptyText}</p>`;

// Раздел с темами: название по центру, справа «+» (новая тема) и поиск по разделу.
function sectionTopicsBlock(section, { isAuthenticated = false, isAdmin = false } = {}) {
  const searchId = `section-search-${section.id}`;
  const formId = `section-new-topic-${section.id}`;
  const canCreate = section.defaultCategoryId != null;
  const plusButton = canCreate
    ? `<button type="button" class="topic-section__tool topic-section__tool--plus" data-action="open-section-topic" aria-label="Новая тема в разделе «${escapeHtml(section.title)}»" title="Новая тема"${isAuthenticated ? ` aria-expanded="false" aria-controls="${formId}"` : ''}>${svgIcon('<path d="M12 5v14M5 12h14"/>')}</button>`
    : '';
  const form = canCreate && isAuthenticated
    ? newTopicFormMarkup(section.defaultCategoryId, { isAdmin, id: formId })
    : '';
  const editIcon = isAdmin ? titleEditIconMarkup('open-edit-section-title') : '';
  const editForm = isAdmin
    ? titleEditFormMarkup({
        formAttr: 'data-edit-section-title-form',
        label: 'Название раздела',
        value: section.title,
        submitAction: 'submit-edit-section-title',
        cancelAction: 'cancel-edit-section-title',
      })
    : '';
  return `<section class="topic-section" data-section-block data-section-id="${section.id}">
    <div class="topic-section__head">
      <h2><span data-section-title>${escapeHtml(section.title)}</span></h2>
      <span class="topic-section__tools">
        ${editIcon}
        <button type="button" class="topic-section__tool" data-action="toggle-section-search" aria-label="Поиск по разделу" title="Поиск по разделу" aria-expanded="false" aria-controls="${searchId}">${svgIcon('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>')}</button>
        ${plusButton}
      </span>
    </div>
    ${editForm}
    <div class="topic-section__search" id="${searchId}" hidden>
      <input type="search" placeholder="Поиск только по разделу «${escapeHtml(section.title)}»" aria-label="Поиск по разделу «${escapeHtml(section.title)}»">
    </div>
    ${form}
    ${topicCards(section.topics || [], 'В этом разделе пока нет тем')}
  </section>`;
}

const homeWelcome = (feed) => {
  const members = format(feed.communityMembersCount ?? 0);
  const todayActive = format(feed.todayActiveMembersCount ?? 0);
  return `<section class="home-bar"><h1>${HOME_WELCOME_TITLE} <span>«${HOME_FORUM_NAME}»</span></h1><p class="home-bar__text">${HOME_WELCOME_TEXT}</p><p class="home-bar__stats"><b>${members}</b> участников · <b>${todayActive}</b> сегодня</p></section>`;
};

// Главная: спец. разделы (без подписи), затем популярные темы обычных разделов.
export const homeTemplate = (
  feed,
  { isAuthenticated = false, isAdmin = false } = {},
) => {
  const special = (feed.specialSections || [])
    .map((section) => sectionTopicsBlock(section, { isAuthenticated, isAdmin }))
    .join('');
  const popular = feed.popularTopics || [];
  const popularBlock = popular.length
    ? `<section class="topic-section"><div class="topic-section__head"><h2>${HOME_POPULAR_TITLE}</h2></div>${topicCards(popular, '')}</section>`
    : '';
  return `${homeWelcome(feed)}${feedTabs('home', isAuthenticated)}${special}${popularBlock}`;
};

// «Разделы»: все разделы подряд, специальные первыми, без групповых подписей.
export const sectionsTemplate = (
  feed,
  { isAuthenticated = false, isAdmin = false } = {},
) => {
  const sections = [...(feed.specialSections || []), ...(feed.sections || [])];
  const adminTools = isAdmin ? homeAdminToolsMarkup() : '';
  return `${feedTabs('sections', isAuthenticated)}${adminTools}${
    sections
      .map((section) => sectionTopicsBlock(section, { isAuthenticated, isAdmin }))
      .join('') || '<p class="replies__empty topic-cards__empty">Разделов пока нет</p>'
  }`;
};

export const sectionTemplate = (
  section,
  { isAdmin = false } = {},
) => {
  const categories = (section.categories || []).map(
    (category) => ({
      ...category,
      isCategory: true,
      isTopic: false,
    }),
  );
  const adminTools = isAdmin
    ? sectionAdminToolsMarkup(section, { showPosition: false })
    : '';
  const editIcon = isAdmin
    ? titleEditIconMarkup('open-edit-section-title')
    : '';
  const editForm = isAdmin
    ? titleEditFormMarkup({
        formAttr: 'data-edit-section-title-form',
        label: 'Название раздела',
        value: section.title,
        submitAction: 'submit-edit-section-title',
        cancelAction: 'cancel-edit-section-title',
      })
    : '';
  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      <b data-section-title-crumb>${escapeHtml(section.title)}</b>
    </div>
    <section
      class="category-section standalone"
      data-section-block
      data-section-id="${section.id}"
    >
      <div class="category-heading">
        <h1>
          <span class="title-with-edit">
            <span data-section-title>${escapeHtml(section.title)}</span>
            ${editIcon}
          </span>
        </h1>
      </div>
      ${editForm}
      ${adminTools}
      <div class="topic-table">${
        categories.length
          ? categories.map(topicRow).join('')
          : '<p class="replies__empty">В этом разделе пока нет категорий</p>'
      }</div>
    </section>`;
};

const accessPanelTemplate = ({
  entity,
  entityId,
  isRestricted,
}) => {
  if (!isRestricted) {
    return '';
  }
  return `<div
      class="acl-panel"
      data-acl-panel
      data-acl-entity="${escapeHtml(entity)}"
      data-acl-id="${escapeHtml(entityId)}"
    >
      <div class="acl-panel__head">
        <h3>Допущенные пользователи</h3>
        <p class="acl-panel__hint">
          Список сохраняется при открытии и повторном скрытии.
        </p>
      </div>
      <div class="acl-panel__search">
        <input
          type="search"
          data-acl-search
          placeholder="Начните вводить имя или выберите из списка…"
          autocomplete="off"
        >
        <div class="acl-panel__results" data-acl-results></div>
      </div>
      <p class="acl-panel__members-label">Добавлены:</p>
      <ul class="acl-panel__members" data-acl-members>
        <li class="acl-panel__empty" data-acl-empty>
          Пока никого нет — выберите пользователей выше
        </li>
      </ul>
      <p class="compose__error" data-acl-error hidden></p>
    </div>`;
};

const restrictedBadge = (isRestricted) =>
  isRestricted
    ? '<span class="acl-badge" title="Скрыто">Скрыто</span>'
    : '';

const ARROW_DOWN_ICON = '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>';
const MORE_ICON = '<circle cx="5" cy="12" r="1.4"/><circle cx="12" cy="12" r="1.4"/><circle cx="19" cy="12" r="1.4"/>';

// Строка под названием темы: автор · когда создана · сообщений · просмотров.
const topicMeta = (topic) => {
  const parts = [];
  if (topic.author) {
    const href = userProfileHref(topic.author.uid);
    const name = escapeHtml(topic.author.name);
    parts.push(`<span class="topic-meta__author">${personAvatar(topic.author, ' avatar--mini')}${
      href ? `<a class="user-link" href="${href}">${name}</a>` : name
    }</span>`);
  }
  const ago = timeAgo(topic.createdAt);
  if (ago) {
    const exact = new Intl.DateTimeFormat('ru-RU', {
      dateStyle: 'long',
      timeStyle: 'short',
      timeZone: 'Europe/Moscow',
    }).format(parseApiDate(topic.createdAt));
    parts.push(`<time datetime="${escapeHtml(topic.createdAt)}" title="${exact}">${ago}</time>`);
  }
  if (Number.isFinite(topic.postsCount) && topic.postsCount > 0) {
    parts.push(`${format(topic.postsCount)} ${plural(topic.postsCount, ['сообщение', 'сообщения', 'сообщений'])}`);
  }
  if (Number.isFinite(topic.views) && topic.views > 0) {
    parts.push(`${format(topic.views)} ${plural(topic.views, ['просмотр', 'просмотра', 'просмотров'])}`);
  }
  return parts.length
    ? `<p class="topic-meta">${parts.join('<span class="topic-meta__dot" aria-hidden="true">·</span>')}</p>`
    : '';
};

export const topicTemplate = (
  topic,
  { isAuthenticated = false, viewer = null } = {},
) => {
  const sectionHref = topic.sectionId
    ? `#/section/${topic.sectionId}`
    : '#/';
  const categoryHref = topic.categoryId
    ? `#/forum/${topic.categoryId}?list=1`
    : '#/active';
  const pageData = topic.posts || {
    items: [],
    page: 1,
    totalPages: 0,
    total: 0,
  };
  const canCompose =
    isAuthenticated
    && (!topic.isClosed || topic.canManage);
  const closedNote = topic.isClosed
    ? topic.canManage
      ? '<p class="topic-page__closed">Тема только для чтения (админ может отвечать).</p>'
      : '<p class="topic-page__closed">Тема только для чтения</p>'
    : '';
  const topicDescription = topic.description
    ? `<p class="topic-page__description">${escapeHtml(topic.description)}</p>`
    : '';
  const compose = canCompose
    ? `<form class="compose" data-compose-root>
        <div class="quote-preview" data-quote-preview hidden></div>
        <div class="compose__field">
          <span class="compose__label">Ваш ответ в теме</span>
          ${richEditorMarkup({
            name: 'body',
            placeholder: 'Напишите сообщение…',
            minRows: 4,
          })}
        </div>
        <div class="compose__actions">
          <button class="button" type="submit">Отправить</button>
          <button class="button button--soft" type="button" data-action="cancel-compose">Свернуть</button>
        </div>
        <p class="compose__error" data-error hidden></p>
      </form>`
    : isAuthenticated
      ? ''
      : `<p class="topic-page__login-hint">Чтобы ответить, <a class="login-button" href="#" data-action="login">войдите</a> в аккаунт.</p>`;

  const sectionCrumb = topic.section
    ? `<a href="${sectionHref}">${escapeHtml(topic.section)}</a><span>›</span>`
    : '';
  const visibilityBtn = topic.canManage
    ? `<button
        class="button button--soft"
        type="button"
        data-action="toggle-topic-visibility"
        data-restricted="${topic.isRestricted ? '1' : '0'}"
      >${topic.isRestricted ? 'Открыть' : 'Скрыть'}</button>`
    : '';
  const closedBtn = topic.canManage
    ? `<button
        class="button button--soft"
        type="button"
        data-action="toggle-topic-closed"
        data-closed="${topic.isClosed ? '1' : '0'}"
      >${topic.isClosed ? 'Разрешить ответы' : 'Закрыть ответы'}</button>`
    : '';
  // Поле «Написать ответ…» раскрывается в полную форму (setComposeVisible в main.js).
  const composePill = canCompose
    ? `<button type="button" class="compose-pill" data-action="open-compose" data-compose-pill>
        ${viewer ? personAvatar(viewer) : ''}<span>Написать ответ…</span>
      </button>`
    : '';
  // Липкая шапка: показывается main.js, когда заголовок темы уходит за верх экрана.
  const stickyBar = `<div class="topic-sticky" data-topic-sticky hidden>
      <div class="topic-sticky__row container">
        <span class="topic-sticky__title" data-topic-title-sticky>${escapeHtml(topic.title)}</span>
        ${canCompose ? '<button class="button" type="button" data-action="open-compose">Ответить</button>' : ''}
      </div>
    </div>`;
  const editTitleBtn = topic.canEditTitle
    ? `<button
        class="button button--soft"
        type="button"
        data-action="open-edit-title"
      >Изменить название</button>`
    : '';
  const editTitleForm = topic.canEditTitle
    ? `<form class="topic-title-edit" data-edit-title-form hidden>
        <label class="topic-title-edit__field">
          <span class="topic-title-edit__label">Название темы</span>
          <input
            class="topic-title-edit__input"
            type="text"
            name="title"
            required
            maxlength="200"
            value="${escapeHtml(topic.title)}"
          >
        </label>
        <div class="topic-title-edit__actions">
          <button
            class="button"
            type="button"
            data-action="submit-edit-title"
          >Сохранить</button>
          <button
            class="button button--soft"
            type="button"
            data-action="cancel-edit-title"
          >Отмена</button>
        </div>
        <p class="compose__error" data-error hidden></p>
      </form>`
    : '';

  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      ${sectionCrumb}
      <a href="${categoryHref}">${escapeHtml(topic.category)}</a><span>›</span>
      <b data-topic-title-crumb>${escapeHtml(topic.title)}</b>
    </div>
    <section
      class="topic-page"
      data-topic-id="${topic.id}"
      data-topic-closed="${topic.isClosed ? '1' : '0'}"
      data-topic-restricted="${topic.isRestricted ? '1' : '0'}"
      data-can-edit-title="${topic.canEditTitle ? '1' : '0'}"
    >
      ${stickyBar}
      <div class="topic-page__head" data-topic-head>
        <div>
          <p class="eyebrow">Обсуждение ${restrictedBadge(topic.isRestricted)}</p>
          <h1 data-topic-title>${escapeHtml(topic.title)}</h1>
          ${topicDescription}
          ${topicMeta(topic)}
          ${closedNote}
        </div>
        <div class="topic-head__tools">
        ${
          canCompose
            ? `<button class="button topic-head__reply" type="button" data-action="open-compose" title="Перейти к форме ответа внизу">${svgIcon(ARROW_DOWN_ICON)}<span class="topic-head__reply-label">Ответить</span></button>`
            : ''
        }
        ${
          visibilityBtn || closedBtn || editTitleBtn
            ? `<details class="topic-menu">
          <summary class="topic-menu__button" aria-label="Действия с темой" title="Действия с темой">${svgIcon(MORE_ICON)}</summary>
          <div class="topic-menu__list">
            ${visibilityBtn}
            ${closedBtn}
            ${editTitleBtn}
          </div>
        </details>`
            : ''
        }
        </div>
      </div>
      ${editTitleForm}
      ${
        topic.canManage
          ? accessPanelTemplate({
              entity: 'topic',
              entityId: topic.id,
              isRestricted: topic.isRestricted,
            })
          : ''
      }
      <div class="posts" data-roots>
        ${pageData.items.map((post) => postCardTemplate(post, { topicAuthorUid: topic.authorUid })).join('') || '<p class="replies__empty">Пока нет сообщений. Будьте первым!</p>'}
      </div>
      <div data-roots-pagination>
        ${paginationTemplate({
          page: pageData.page,
          totalPages: pageData.totalPages,
          total: pageData.total,
          prefix: 'roots',
        })}
      </div>
      <div class="topic-reply">
        ${composePill}
        ${compose}
      </div>
    </section>`;
};

export const listTemplate = (title, items, { tab, isAuthenticated = false } = {}) =>
  tab
    ? `${feedTabs(tab, isAuthenticated)}<section class="topic-section"><div class="topic-section__head"><h1>${escapeHtml(title)}</h1></div>${topicCards(items, 'Тем пока нет')}</section>`
    : `<div class="breadcrumbs"><a href="#/">Форум</a><span>›</span><b>${escapeHtml(title)}</b></div><section class="category-section standalone category-section--with-views"><div class="category-heading"><h1>${escapeHtml(title)}</h1></div><div class="topic-table">${items.map(topicRow).join('')}</div></section>`;

function newTopicFormMarkup(categoryId, { isAdmin = false, id = '' } = {}) {
  const adminTopicFields = isAdmin
    ? `<label class="acl-toggle">
        <input
          type="checkbox"
          name="is_restricted"
          data-new-topic-restricted
        >
        <span>Скрытая тема</span>
      </label>
      <label class="acl-toggle">
        <input
          type="checkbox"
          name="is_closed"
          data-new-topic-closed
        >
        <span>Только для чтения</span>
      </label>
      <div
        class="acl-create"
        data-new-topic-acl
        hidden
      >
        <label>
          <span>Допустить пользователей</span>
          <input
            type="search"
            data-new-topic-search
            placeholder="Начните вводить имя или выберите из списка…"
            autocomplete="off"
          >
        </label>
        <div
          class="acl-panel__results"
          data-new-topic-results
        ></div>
        <p class="acl-panel__members-label">Добавлены:</p>
        <ul
          class="acl-panel__members"
          data-new-topic-members
        ></ul>
      </div>`
    : '';
  return `<form class="compose new-topic-form" data-new-topic-form data-category-id="${categoryId}"${id ? ` id="${id}"` : ''}>
        <label class="compose__field">
          <span class="compose__label">Название темы</span>
          <input
            type="text"
            name="title"
            required
            maxlength="200"
            placeholder="О чём эта тема?"
          >
        </label>
        <label class="compose__field">
          <span class="compose__label">Описание <small>(необязательно)</small></span>
          <textarea
            name="description"
            rows="2"
            maxlength="2000"
            placeholder="Коротко: о чём тема"
          ></textarea>
        </label>
        <div class="compose__field">
          <span class="compose__label">Первое сообщение</span>
          ${richEditorMarkup({
            name: 'body',
            placeholder: 'Напишите сообщение…',
            minRows: 5,
          })}
        </div>
        ${adminTopicFields}
        <div class="compose__actions">
          <button class="button" type="submit">Создать тему</button>
          <button
            class="button button--soft"
            type="button"
            data-action="cancel-new-topic"
          >Отмена</button>
        </div>
        <p class="compose__error" data-error hidden></p>
      </form>`;
}

export const forumTemplate = (
  forum,
  { isAuthenticated = false, isAdmin = false } = {},
) => {
  const sectionHref = forum.sectionId
    ? `#/section/${forum.sectionId}`
    : '#/';
  const sectionCrumb = forum.section
    ? `<a href="${sectionHref}">${escapeHtml(forum.section)}</a><span>›</span>`
    : '';
  const description = forum.description
    ? `<div class="forum-page__description">${escapeHtml(forum.description)}</div>`
    : '<div class="forum-page__description"></div>';
  const newTopicButton = isAuthenticated
    ? '<button type="button" class="button" data-action="open-new-topic">Новая тема</button>'
    : '<a class="button" href="#" data-action="login">Новая тема</a>';
  const visibilityBtn = forum.canManage
    ? `<button
        type="button"
        class="button button--soft"
        data-action="toggle-category-visibility"
        data-restricted="${forum.isRestricted ? '1' : '0'}"
      >${forum.isRestricted ? 'Открыть' : 'Скрыть'}</button>`
    : '';
  const newTopicForm = isAuthenticated
    ? newTopicFormMarkup(forum.id, { isAdmin })
    : '';
  const meta = `<div class="forum-page__meta">
      ${description}
      <div class="forum-page__meta-spacer" aria-hidden="true"></div>
      <div class="forum-page__toolbar">
        ${visibilityBtn}
        ${newTopicButton}
      </div>
    </div>`;
  const canRename = Boolean(forum.canManage || isAdmin);
  const editIcon = canRename
    ? titleEditIconMarkup('open-edit-category-title')
    : '';
  const editForm = canRename
    ? titleEditFormMarkup({
        formAttr: 'data-edit-category-title-form',
        label: 'Название категории',
        value: forum.title,
        submitAction: 'submit-edit-category-title',
        cancelAction: 'cancel-edit-category-title',
      })
    : '';
  const titleHtml = `<span class="title-with-edit">
      <span data-category-title>${escapeHtml(forum.title)}</span>
      ${restrictedBadge(forum.isRestricted)}
      ${editIcon}
    </span>`;
  const aclBlock = forum.canManage
    ? accessPanelTemplate({
        entity: 'category',
        entityId: forum.id,
        isRestricted: forum.isRestricted,
      })
    : '';
  return `<div class="breadcrumbs"><a href="#/">Форум</a><span>›</span>${sectionCrumb}<b data-category-title-crumb>${escapeHtml(forum.title)}</b></div><section class="category-section standalone category-section--topics category-section--with-views" data-forum-page data-category-id="${forum.id}" data-category-restricted="${forum.isRestricted ? '1' : '0'}"><div class="category-heading"><h1>${titleHtml}</h1></div>${editForm}${meta}${aclBlock}${newTopicForm}<div class="topic-table">${forum.topicList.length ? forum.topicList.map(topicRow).join('') : '<p class="replies__empty">В этой категории пока нет тем</p>'}</div></section>`;
};

export const profileTemplate = (profile) => {
  const name = profile.display_name || profile.username;
  const avatarSrc = profile.has_avatar
    ? (profile.avatar_url || `/api/users/${profile.uid}/avatar`)
    : '';
  const avatar = avatarSrc
    ? `<img class="profile-avatar__img" src="${escapeHtml(avatarSrc)}?t=${Date.now()}" alt="">`
    : `<span class="avatar profile-avatar__fallback">${escapeHtml(profile.initials || '?')}</span>`;
  const postsCount = new Intl.NumberFormat('ru-RU').format(
    profile.posts_count ?? 0,
  );
  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      <b>Мой профиль</b>
    </div>
    <section class="profile-page">
      <div class="profile-card">
        <div class="profile-card__head">
          <div class="profile-avatar">${avatar}</div>
          <div>
            <p class="eyebrow">Аккаунт</p>
            <h1 data-profile-title>${escapeHtml(name)}</h1>
            <p class="profile-card__meta">@${escapeHtml(profile.username)}</p>
          </div>
        </div>
        <dl class="profile-stats">
          <div>
            <dt>Написано сообщений</dt>
            <dd>${postsCount}</dd>
          </div>
        </dl>
        <form class="profile-form" data-profile-form>
          <label class="auth-field">
            <span>Никнейм</span>
            <input
              type="text"
              name="display_name"
              maxlength="120"
              required
              value="${escapeHtml(profile.display_name || '')}"
            >
          </label>
          <label class="auth-field">
            <span>Фотография</span>
            <input
              type="file"
              name="avatar_file"
              accept="image/jpeg,image/png,image/webp"
            >
          </label>
          <div class="profile-form__actions">
            <button class="button" type="submit">Сохранить</button>
            ${
              profile.has_avatar
                ? `<button
              class="button button--soft"
              type="button"
              data-action="clear-avatar"
            >Убрать фото</button>`
                : ''
            }
          </div>
          <p class="auth-error" data-error hidden></p>
          <p class="auth-success" data-success hidden></p>
        </form>
        <div class="profile-actions">
          <a
            class="button button--soft"
            href="#"
            data-action="change-password"
          >Сменить пароль</a>
        </div>
      </div>
    </section>`;
};

export const publicProfileTemplate = (
  profile,
  { isAuthenticated = false, isSelf = false } = {},
) => {
  const name = profile.display_name || profile.username;
  const avatarSrc = profile.has_avatar
    ? (profile.avatar_url || `/api/users/${profile.uid}/avatar`)
    : '';
  const avatar = avatarSrc
    ? `<img class="profile-avatar__img" src="${escapeHtml(avatarSrc)}" alt="">`
    : `<span class="avatar profile-avatar__fallback">${escapeHtml(profile.initials || '?')}</span>`;
  const postsCount = format(profile.posts_count ?? 0);
  const topicsCount = format(profile.topics_count ?? 0);
  const status = profile.is_active ? 'Активен' : 'Неактивен';
  let messageAction = '';
  if (isAuthenticated && !isSelf) {
    messageAction = `<div class="profile-actions">
      <a
        class="button"
        href="#/chats/new/${escapeHtml(profile.uid)}"
      >Написать личное сообщение</a>
    </div>`;
  } else if (!isAuthenticated) {
    messageAction = `<div class="profile-actions">
      <a
        class="button"
        href="#"
        data-action="login"
      >Войти, чтобы написать</a>
    </div>`;
  }
  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      <b>Профиль</b>
    </div>
    <section class="profile-page">
      <div class="profile-card">
        <div class="profile-card__head">
          <div class="profile-avatar">${avatar}</div>
          <div>
            <p class="eyebrow">Участник</p>
            <h1>${escapeHtml(name)}</h1>
            <p class="profile-card__meta">@${escapeHtml(profile.username)}</p>
          </div>
        </div>
        <dl class="profile-stats">
          <div>
            <dt>Зарегистрирован</dt>
            <dd class="profile-stats__text">${escapeHtml(formatProfileDate(profile.created_at))}</dd>
          </div>
          <div>
            <dt>Последнее посещение</dt>
            <dd class="profile-stats__text">${escapeHtml(formatProfileDate(profile.last_seen_at))}</dd>
          </div>
          <div>
            <dt>Сообщений</dt>
            <dd>${postsCount}</dd>
          </div>
          <div>
            <dt>Созданных тем</dt>
            <dd>${topicsCount}</dd>
          </div>
          <div>
            <dt>Статус</dt>
            <dd class="profile-stats__text">${escapeHtml(status)}</dd>
          </div>
        </dl>
        ${messageAction}
      </div>
    </section>`;
};

const chatPeerAvatar = (peer) => {
  if (peer?.avatarUrl) {
    return `<img class="avatar avatar--image chat-row__avatar" src="${escapeHtml(peer.avatarUrl)}" alt="">`;
  }
  return `<span class="avatar chat-row__avatar">${escapeHtml(peer?.initials || '?')}</span>`;
};

const formatChatBadgeCount = (count) => {
  const value = Number(count) || 0;
  if (value <= 0) {
    return '';
  }
  return value > 20 ? '20+' : String(value);
};

export const chatListItemTemplate = (
  chat,
  { activeId = null } = {},
) => {
  const isActive = String(chat.id) === String(activeId);
  const preview = chat.lastMessage?.body
    || 'Нет сообщений';
  const time = chat.lastMessage?.time || chat.updatedTime || '';
  const badgeLabel = formatChatBadgeCount(chat.unreadCount);
  const badgeText = badgeLabel
    ? escapeHtml(badgeLabel)
    : '0';
  const badgeHidden = badgeLabel ? '' : ' hidden';
  const badge = (
    `<span class="chat-row__badge"`
    + ` data-chat-row-badge${badgeHidden}>`
    + `${badgeText}</span>`
  );
  return `<a
    class="chat-row${isActive ? ' is-active' : ''}"
    href="#/chats/${chat.id}"
    data-chat-id="${chat.id}"
  >
    ${chatPeerAvatar(chat.peer)}
    <div class="chat-row__body">
      <div class="chat-row__top">
        <b>${escapeHtml(chat.peer?.displayName || 'Участник')}</b>
        <span>${escapeHtml(time)}</span>
      </div>
      <div class="chat-row__bottom">
        <p class="chat-row__preview">${escapeHtml(preview)}</p>
        ${badge}
      </div>
    </div>
  </a>`;
};

const chatBubbleTemplate = (message) => {
  const mine = message.isMine ? ' chat-bubble--own' : '';
  const unread =
    !message.isMine && !message.readAt
      ? ' data-chat-unread="1"'
      : '';
  return `<div class="chat-bubble${mine}" data-message-id="${message.id}"${unread}>
    <div class="chat-bubble__text">${renderFormattedBody(message.body)}</div>
    <time class="chat-bubble__time">${escapeHtml(message.time || '')}</time>
  </div>`;
};

export const chatsPageTemplate = (
  {
    chats = [],
    activeChatId = null,
    peer = null,
    messages = [],
  } = {},
) => {
  const listHtml = chats.length
    ? chats
        .map((chat) =>
          chatListItemTemplate(chat, {
            activeId: activeChatId,
          }),
        )
        .join('')
    : '<p class="chats-empty">Пока нет диалогов. Напишите кому-нибудь из профиля.</p>';

  let threadHtml = `
    <div class="chats-thread chats-thread--empty">
      <p>Выберите диалог слева или напишите участнику из профиля.</p>
    </div>`;

  if (activeChatId && peer) {
    const avatar = chatPeerAvatar(peer);
    const messagesHtml = messages.length
      ? messages.map(chatBubbleTemplate).join('')
      : '<p class="chats-empty">Напишите первое сообщение</p>';
    threadHtml = `
      <div class="chats-thread" data-chat-thread data-chat-id="${activeChatId}">
        <header class="chats-thread__head">
          <a class="chats-thread__back" href="#/chats" aria-label="К списку чатов">←</a>
          <a class="chats-thread__peer user-link" href="#/users/${escapeHtml(peer.uid)}">
            ${avatar}
            <div>
              <b>${escapeHtml(peer.displayName || 'Участник')}</b>
              <small>@${escapeHtml(peer.username || '')}</small>
            </div>
          </a>
        </header>
        <div class="chats-messages" data-chat-messages>
          ${messagesHtml}
        </div>
        <form class="chats-composer" data-chat-composer data-chat-id="${activeChatId}">
          ${richEditorMarkup({
            name: 'body',
            placeholder: 'Сообщение…',
            minRows: 1,
          })}
          <button class="button" type="submit">Отправить</button>
          <p class="compose__error" data-error hidden></p>
        </form>
      </div>`;
  }

  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      <b>Чаты</b>
    </div>
    <section class="chats-layout" data-chats-page>
      <aside class="chats-sidebar">
        <div class="chats-sidebar__head">
          <h1>Чаты</h1>
        </div>
        <div class="chats-list" data-chats-list>
          ${listHtml}
        </div>
      </aside>
      ${threadHtml}
    </section>`;
};

export const contactTemplate = (contact) => {
  const title = contact.title || 'Связаться';
  const authorName = contact.authorName || '';
  const bio = contact.bio || '';
  const photoUrl = contact.photoUrl || '';
  const telegramUrl = contact.telegramUrl || '#';
  const whatsappUrl = contact.whatsappUrl || '#';
  const photo = photoUrl
    ? `<img
        class="contact-page__photo"
        src="${escapeHtml(photoUrl)}"
        alt="${escapeHtml(authorName || 'Фото автора форума')}"
      >`
    : `<div class="contact-page__photo contact-page__photo--placeholder" aria-hidden="true">◌</div>`;
  const nameParts = authorName.trim().split(/\s+/).filter(Boolean);
  const surname = nameParts[0] || '';
  const givenNames = nameParts.slice(1).join(' ');
  const authorHtml = surname
    ? `<p class="contact-card__name">
        <span class="contact-card__name-surname">${escapeHtml(surname)}</span>
        ${
          givenNames
            ? `<span class="contact-card__name-given">${escapeHtml(givenNames)}</span>`
            : ''
        }
      </p>`
    : '';
  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      <b>Связаться</b>
    </div>
    <section class="contact-page">
      <article class="contact-card">
        <div class="contact-card__media">
          ${photo}
        </div>
        <div class="contact-card__body">
          <p class="eyebrow">Контакты</p>
          <h1>${escapeHtml(title)}</h1>
          <p class="contact-card__bio">${escapeHtml(bio)}</p>
        </div>
        ${authorHtml}
        <div class="contact-card__actions">
          <a
            class="button contact-card__btn contact-card__btn--telegram"
            href="${escapeHtml(telegramUrl)}"
            target="_blank"
            rel="noopener noreferrer"
          >Telegram</a>
          <a
            class="button button--soft contact-card__btn contact-card__btn--whatsapp"
            href="${escapeHtml(whatsappUrl)}"
            target="_blank"
            rel="noopener noreferrer"
          >WhatsApp</a>
        </div>
      </article>
    </section>`;
};

export const supportTemplate = ({
  email = '',
  emailLocked = false,
  emailMissing = false,
} = {}) => {
  const emailHint = emailMissing
    ? `<p class="support-page__hint support-page__hint--warn">
        В профиле не указан email. Добавьте его в аккаунте,
        чтобы отправить обращение.
      </p>`
    : emailLocked
      ? `<p class="support-page__hint">
          Обращение будет отправлено на email из вашего профиля.
        </p>`
      : `<p class="support-page__hint">
          Укажите email, на который мы сможем ответить.
          Можно отправить не более 2 обращений в сутки.
        </p>`;
  const emailReadonly = emailLocked ? 'readonly' : '';
  const emailRequired = emailLocked ? '' : 'required';
  const submitDisabled = emailMissing ? 'disabled' : '';
  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      <b>Техподдержка</b>
    </div>
    <section class="support-page">
      <article class="support-card">
        <p class="eyebrow">Помощь</p>
        <h1>Техническая поддержка</h1>
        <p class="support-card__lead">
          Опишите проблему или вопрос по работе форума.
          Мы ответим на указанный адрес электронной почты.
        </p>
        ${emailHint}
        <form class="support-form" data-support-form>
          <label class="auth-field">
            <span>Тема</span>
            <input
              type="text"
              name="subject"
              maxlength="200"
              required
              placeholder="Кратко опишите тему"
            >
          </label>
          <label class="auth-field">
            <span>Email</span>
            <input
              type="email"
              name="email"
              maxlength="320"
              ${emailRequired}
              ${emailReadonly}
              value="${escapeHtml(email)}"
              placeholder="name@example.com"
            >
          </label>
          <label class="auth-field">
            <span>Сообщение</span>
            <textarea
              name="body"
              rows="8"
              maxlength="5000"
              required
              placeholder="Подробно опишите ситуацию"
            ></textarea>
          </label>
          <div class="support-form__actions">
            <button
              class="button"
              type="submit"
              ${submitDisabled}
            >Отправить</button>
          </div>
          <p class="auth-error" data-error hidden></p>
          <p class="auth-success" data-success hidden></p>
        </form>
      </article>
    </section>`;
};

export const notFoundTemplate = `<section class="empty-state"><span>◌</span><h1>Страница пока не найдена</h1><p>Возможно, она ещё не создана.</p><a class="button" href="#/">Вернуться на главную</a></section>`;

export const accountDeletedTemplate = `<section class="empty-state"><span>◌</span><h1>Аккаунт удалён</h1><p>Ваш аккаунт был удалён администрацией форума. Войти с этими данными больше нельзя.</p><a class="button" href="#/">Понятно</a></section>`;

export const registrationDeniedTemplate = `<section class="empty-state"><span>◌</span><h1>Регистрация недоступна</h1><p>Создать аккаунт с этим email или IP нельзя. Если считаете, что это ошибка, напишите в поддержку.</p><a class="button" href="#/">Понятно</a></section>`;

export const rulesTemplate = (sections) => {
  const body = (sections || [])
    .map((section) => {
      const paragraphs = (section.paragraphs || [])
        .map(
          (text) =>
            `<p>${escapeHtml(text)}</p>`,
        )
        .join('');
      const items = section.items?.length
        ? `<ol class="rules-page__list">${section.items
            .map(
              (item) =>
                `<li>${escapeHtml(item)}</li>`,
            )
            .join('')}</ol>`
        : '';
      return `<section class="rules-page__section">
        <h2>${escapeHtml(section.title)}</h2>
        ${paragraphs}
        ${items}
      </section>`;
    })
    .join('');

  return `<div class="breadcrumbs">
      <a href="#/">Форум</a><span>›</span>
      <b>Правила</b>
    </div>
    <article class="rules-page">
      <header class="rules-page__header">
        <h1>Правила форума</h1>
        <p>
          Общие нормы общения для участников
          «Диагностика кармы. Взгляд изнутри».
        </p>
      </header>
      ${body}
    </article>`;
};
