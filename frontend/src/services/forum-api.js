import { API_BASE_URL } from '../config.js';

const formatDateTime = (value) => {
  if (!value) {
    return '';
  }
  let raw = String(value);
  // Naive datetime из API — UTC без суффикса зоны
  const hasZone = /[zZ]|[+-]\d{2}:?\d{2}$/.test(raw);
  if (
    /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(raw) &&
    !hasZone
  ) {
    raw = `${raw.replace(' ', 'T')}Z`;
  }
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Moscow',
  }).format(date);
};

const mapTopicRow = (topic) => ({
  id: topic.id,
  title: topic.title,
  description: topic.description || '',
  posts: topic.posts_count ?? 0,
  views: topic.views_count ?? 0,
  position: topic.position ?? 99,
  isRestricted: Boolean(topic.is_restricted),
  isClosed: Boolean(topic.is_closed),
  isPinned: Boolean(topic.is_pinned),
  canManage: Boolean(topic.can_manage),
  author: topic.author
    ? {
        uid: topic.author.uid,
        name: topic.author.display_name,
        initials: topic.author.initials,
        avatarUrl: topic.author.avatar_url || null,
      }
    : null,
  firstPost: topic.first_post || '',
  lastPost: topic.last_post
    ? {
        title: topic.last_post.title,
        author: topic.last_post.author,
        authorUid: topic.last_post.author_uid || null,
        time: formatDateTime(topic.last_post.created_at),
        createdAt: topic.last_post.created_at,
        activity: topic.last_post.activity,
        topicId: topic.last_post.topic_id ?? topic.id,
      }
    : {
        title: topic.title,
        author: '—',
        authorUid: null,
        time: '',
        topicId: topic.id,
      },
});

// Темы вне страницы своей категории: к каждой добавляется её категория.
const mapTopicRowsWithCategory = (topics, categories) => {
  const byId = new Map(categories.map(({ id, title }) => [id, { id, title }]));
  return topics.map((topic) => ({
    ...mapTopicRow(topic),
    category: byId.get(topic.category_id),
  }));
};

const mapCategory = (category) => ({
  id: category.id,
  title: category.title,
  position: category.position,
  isSpecial: Boolean(category.is_topic),
  topics: (category.topics || []).map(mapTopicRow),
});

const mapAccessMember = (member) => ({
  uid: member.uid,
  username: member.username,
  displayName: member.display_name,
  initials: member.initials,
  avatarUrl: member.avatar_url || null,
});

const mapQuotedPost = (quoted) => {
  if (!quoted) {
    return null;
  }
  return {
    id: quoted.id,
    bodySnippet: quoted.body_snippet || '',
    author: quoted.author_display_name || '',
    authorUid: quoted.author_uid || null,
    jumpTarget: quoted.jump_target || `#post-${quoted.id}`,
  };
};

const mapPost = (post) => ({
  id: post.id,
  body: post.body,
  text: post.body,
  createdAt: post.created_at,
  updatedAt: post.updated_at,
  date: formatDateTime(post.created_at),
  isTopicStarter: Boolean(post.is_topic_starter),
  replyToPostId: post.reply_to_post_id ?? null,
  isRoot: post.reply_to_post_id == null,
  quotedPost: mapQuotedPost(post.quoted_post),
  repliesCount: post.replies_count ?? 0,
  canEdit: Boolean(post.can_edit),
  author: post.author?.display_name || '',
  authorUid: post.author?.uid || null,
  initials: post.author?.initials || '?',
  avatarUrl: post.author?.avatar_url || null,
  replyAuthors: (post.reply_authors || []).map((author) => ({
    uid: author.uid,
    name: author.display_name,
    initials: author.initials || '?',
    avatarUrl: author.avatar_url || null,
  })),
});

const mapPaginatedPosts = (payload) => ({
  items: (payload.items || []).map(mapPost),
  page: payload.page || 1,
  pageSize: payload.page_size || 20,
  total: payload.total || 0,
  totalPages: payload.total_pages || 0,
});

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: 'include',
    headers: {
      Accept: 'application/json',
      ...(options.body
        ? { 'Content-Type': 'application/json' }
        : {}),
      ...(options.headers || {}),
    },
    ...options,
  });

  let data = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    const detail =
      (data && (data.detail || data.message)) ||
      response.statusText;
    const message = Array.isArray(detail)
      ? detail
          .map((item) => item.msg || JSON.stringify(item))
          .join('; ')
      : String(detail);
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export const forumApi = {
  // Порядок как на странице «Категории»: сначала специальные.
  async getCategories() {
    const categories = await request('/api/categories');
    return categories.sort(
      (a, b) => b.is_topic - a.is_topic || a.position - b.position,
    );
  },

  async getHomeFeed() {
    const feed = await request('/api/home/feed');
    return {
      specialCategories: (feed.special_categories || []).map(mapCategory),
      categories: (feed.categories || []).map(mapCategory),
      specialTopics: mapTopicRowsWithCategory(
        feed.special_topics || [],
        [...(feed.special_categories || []), ...(feed.categories || [])],
      ),
      popularTopics: mapTopicRowsWithCategory(
        feed.popular_topics || [],
        feed.categories || [],
      ),
      communityMembersCount: feed.community_members_count ?? null,
      todayActiveMembersCount: feed.today_active_members_count ?? null,
    };
  },

  async getCategory(id) {
    return mapCategory(await request(`/api/categories/${id}`));
  },

  async getTopic(id, { page = 1, pageSize } = {}) {
    const params = new URLSearchParams();
    params.set('page', String(page));
    if (pageSize) {
      params.set('page_size', String(pageSize));
    }
    const topic = await request(
      `/api/topics/${id}?${params.toString()}`,
    );
    return {
      id: topic.id,
      title: topic.title,
      description: topic.description || '',
      category: topic.category?.title || '',
      categoryId: topic.category?.id,
      isSpecial: Boolean(topic.is_topic),
      isClosed: Boolean(topic.is_closed),
      isRestricted: Boolean(topic.is_restricted),
      authorUid: topic.author_uid || null,
      author: topic.author
        ? {
            uid: topic.author.uid,
            name: topic.author.display_name,
            initials: topic.author.initials || '?',
            avatarUrl: topic.author.avatar_url || null,
          }
        : null,
      createdAt: topic.created_at || null,
      postsCount: topic.posts_count ?? null,
      views: topic.views_count ?? null,
      canManage: Boolean(topic.can_manage),
      canEditTitle: Boolean(topic.can_edit_title),
      postEditWindowHours: topic.post_edit_window_hours ?? 168,
      topicEditWindowHours:
        topic.topic_edit_window_hours ?? 24,
      posts: mapPaginatedPosts(topic.posts || {}),
    };
  },

  async updateTopicTitle(topicId, title) {
    return request(`/api/topics/${topicId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    });
  },

  async getTopicPosts(topicId, { page = 1, pageSize } = {}) {
    const params = new URLSearchParams();
    params.set('page', String(page));
    if (pageSize) {
      params.set('page_size', String(pageSize));
    }
    const payload = await request(
      `/api/topics/${topicId}/posts?${params.toString()}`,
    );
    return mapPaginatedPosts(payload);
  },

  async getLastPostLocation(topicId) {
    const place = await request(`/api/topics/${topicId}/last-post`);
    return {
      postId: place.id,
      parentPostId: place.parent_post_id,
      rootsPage: place.roots_page,
      repliesPage: place.replies_page,
    };
  },

  async getPostReplies(postId, { page = 1, pageSize } = {}) {
    const params = new URLSearchParams();
    params.set('page', String(page));
    if (pageSize) {
      params.set('page_size', String(pageSize));
    }
    const payload = await request(
      `/api/posts/${postId}/replies?${params.toString()}`,
    );
    return mapPaginatedPosts(payload);
  },

  async createTopicPost(topicId, body, quotedPostId = null) {
    const payload = { body };
    if (quotedPostId != null) {
      payload.quoted_post_id = quotedPostId;
    }
    const post = await request(
      `/api/topics/${topicId}/posts`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    );
    return mapPost(post);
  },

  async createReply(postId, body, quotedPostId = null) {
    const payload = { body };
    if (quotedPostId != null) {
      payload.quoted_post_id = quotedPostId;
    }
    const post = await request(
      `/api/posts/${postId}/replies`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    );
    return mapPost(post);
  },

  async updatePost(postId, body, quotedPostId = null) {
    const post = await request(`/api/posts/${postId}`, {
      method: 'PATCH',
      body: JSON.stringify({
        body,
        quoted_post_id: quotedPostId,
      }),
    });
    return mapPost(post);
  },

  async deletePost(postId) {
    return request(`/api/posts/${postId}`, { method: 'DELETE' });
  },

  async search(q, categoryId) {
    const params = new URLSearchParams({ q });
    if (categoryId) {
      params.set('category_id', categoryId);
    }
    const [found, categories] = await Promise.all([
      request(`/api/search?${params}`),
      request('/api/categories'),
    ]);
    return {
      category: categories.find(({ id }) => String(id) === categoryId),
      categories: found.categories,
      topics: mapTopicRowsWithCategory(found.topics, categories),
      posts: found.posts.map((post) => ({
        id: post.id,
        topicId: post.topic_id,
        topicTitle: post.topic_title,
        author: post.author,
        date: formatDateTime(post.created_at),
        snippet: post.snippet,
        parentId: post.parent_post_id,
        page: post.roots_page,
        repliesPage: post.replies_page || 1,
      })),
    };
  },

  async getTopics(filter) {
    const params = new URLSearchParams();
    if (filter === 'active' || filter === 'participated') {
      params.set('filter', filter);
    }
    const query = params.toString();
    const path = query
      ? `/api/topics?${query}`
      : '/api/topics';
    const [topics, categories] = await Promise.all([
      request(path),
      request('/api/categories'),
    ]);
    return mapTopicRowsWithCategory(topics, categories);
  },

  async createTopic(
    categoryId,
    {
      title,
      body,
      description,
      isRestricted = false,
      isClosed = false,
      allowedUserUids = [],
    },
  ) {
    const payload = {
      title,
      body,
      is_restricted: Boolean(isRestricted),
      is_closed: Boolean(isClosed),
      allowed_user_uids: allowedUserUids,
    };
    if (description != null && description !== '') {
      payload.description = description;
    }
    return request(`/api/categories/${categoryId}/topics`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async createCategory({ title, isTopic = false }) {
    return request('/api/categories', {
      method: 'POST',
      body: JSON.stringify({
        title,
        is_topic: Boolean(isTopic),
      }),
    });
  },

  async updateCategoryTitle(categoryId, title) {
    return request(`/api/categories/${categoryId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    });
  },

  // Соседей внутри своей шкалы (специальные / обычные) сдвигает бэкенд.
  async moveCategory(categoryId, position) {
    return request(`/api/categories/${categoryId}`, {
      method: 'PATCH',
      body: JSON.stringify({ position }),
    });
  },

  async setCategorySpecial(categoryId, isSpecial) {
    return request(`/api/categories/${categoryId}`, {
      method: 'PATCH',
      body: JSON.stringify({ is_topic: isSpecial }),
    });
  },

  async deleteCategory(categoryId) {
    return request(`/api/categories/${categoryId}`, { method: 'DELETE' });
  },

  async deleteTopic(topicId) {
    return request(`/api/topics/${topicId}`, { method: 'DELETE' });
  },

  async searchUsers(query = '', limit = 30) {
    const params = new URLSearchParams();
    params.set('q', query || '');
    params.set('limit', String(limit));
    const users = await request(
      `/api/users/search?${params.toString()}`,
    );
    return (users || []).map((user) => ({
      uid: user.uid,
      username: user.username,
      displayName: user.display_name,
      initials: user.initials,
      avatarUrl: user.avatar_url || null,
    }));
  },

  async getTopicMembers(topicId) {
    const members = await request(
      `/api/topics/${topicId}/members`,
    );
    return (members || []).map(mapAccessMember);
  },

  async setTopicMembers(topicId, userUids) {
    const members = await request(
      `/api/topics/${topicId}/members`,
      {
        method: 'PUT',
        body: JSON.stringify({ user_uids: userUids }),
      },
    );
    return (members || []).map(mapAccessMember);
  },

  async setTopicVisibility(topicId, isRestricted) {
    return request(`/api/topics/${topicId}/visibility`, {
      method: 'PATCH',
      body: JSON.stringify({
        is_restricted: Boolean(isRestricted),
      }),
    });
  },

  async setTopicClosed(topicId, isClosed) {
    return request(`/api/topics/${topicId}/closed`, {
      method: 'PATCH',
      body: JSON.stringify({
        is_closed: Boolean(isClosed),
      }),
    });
  },

  async setTopicSpecial(topicId, isSpecial) {
    return request(`/api/topics/${topicId}/special`, {
      method: 'PATCH',
      body: JSON.stringify({ is_topic: isSpecial }),
    });
  },

  async getUserProfile(userUid) {
    return request(`/api/users/${userUid}`);
  },

  async getContactPage() {
    const payload = await request('/api/contact');
    return {
      title: payload.title || 'Связаться',
      authorName: payload.author_name || '',
      bio: payload.bio || '',
      photoUrl: payload.photo_url || '',
      telegramUrl: payload.telegram_url || '',
      whatsappUrl: payload.whatsapp_url || '',
    };
  },

  async submitSupportTicket({ subject, body, email }) {
    return request('/api/support/tickets', {
      method: 'POST',
      body: JSON.stringify({
        subject,
        body,
        email: email || null,
      }),
    });
  },
};
