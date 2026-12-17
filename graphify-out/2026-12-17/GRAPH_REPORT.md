# Graph Report - Forum  (2026-12-17)

## Corpus Check
- 177 files · ~81,692 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 24 file(s) not represented in the graph (top: .Identifier 7, (none) 4, .ftl 3)

## Summary
- 2524 nodes · 6617 edges · 137 communities (83 shown, 54 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 428 edges (avg confidence: 0.92)
- Token cost: 108,521 input · 0 output

## Graph Freshness
- Built from commit: `25ae16b6`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Domain Errors & Topic Routers
- Section/Category Repositories
- API Response Schemas
- test_acl.py
- ORM Models & Mixins
- exceptions.py
- ACL & User Handlers
- Frontend App Bootstrap
- Notifications Repo & Tests
- Command Definitions
- handlers/topics.py
- Topic Views Tracking
- Users Repository
- assemblers.py
- Keycloak Registration Terms SPI
- Rich Text & Emoji UI
- pytest
- FastAPI App & Admin Views
- Guest Visit Tracking
- App Configuration
- Frontend HTML Templates
- Direct Chats Repository
- Anti-Spam Guard
- handlers/visitors.py
- Keycloak Client & Lifespan
- Content ACL Repository
- Topic Title Editing
- AbstractUnitOfWork
- Unit of Work Session
- OIDC Login Callback
- Auth Cookies
- Message Body Sanitizing
- User Registration & Deletion
- routers/topics.py
- Client IP Extraction
- CI Workflow
- Domain Events
- test_topic_closed.py
- handlers/acl.py
- ACL Commands
- Frontend Form Handlers
- SQLAdmin Setup
- Keycloak Config
- TopicViewRepository
- Frontend API Clients
- routers/users.py
- Compose Dev Services
- Repository Errors
- Compose Keycloak Env
- get-docker.sh
- AbstractRepository
- finalize_guest_cookie_after_login
- Compose Dev Service Fields
- Prod Keycloak Env
- Category Summaries
- Admin Keycloak Auth
- Prod App Networks
- Prod App Dependencies
- Prod Keycloak DB
- Forum API Adapter
- Post Listing Queries
- SQLAdmin Macros
- Topic Views Cleanup Task
- Compose Dev Deps
- Frontend Draft ACL Forms
- Registration Terms Docs
- Deleted Account Login
- Support Ticket Schema
- General Logging Config
- Compose Dev Builds
- Compose Dev Volumes
- Prod App Service A
- Prod App Service B
- Compose Dev Healthchecks
- Compose Dev Resources
- Prod Keycloak Networks
- Prod Keycloak Postgres
- DirectMessage
- Prod Taskiq Services
- Prod App Service C
- Default Section Script
- Contact Page
- Sections Router
- Stale Guests Cleanup Task
- Prod App Volumes
- Prod DB Environment
- Prod App Healthchecks
- Compose Dev Keycloak DB
- Compose Dev Taskiq
- Prod Keycloak Healthcheck
- Frontend Shell Docs
- Architecture Docs (CQRS/UoW)
- Admin Panel Docs
- Taskiq & Notifications Docs
- Admin Delete Consent Flow
- JSON Log Formatter
- Prod App Builds
- Compose Dev Misc Service
- Prod API Service
- Prod Keycloak Volumes
- get_change_password_url
- repositories/topic_views.py
- Prod Keycloak Limits
- fastapi_app.py
- example_background_task
- CLAUDE.md
- Frontend Mock Data
- App Start Script
- Test DB Script
- Scheduler Script
- Worker Script
- Forum Logos
- Contact Photo
- Logout Icon
- Keycloak SPI Maven

## God Nodes (most connected - your core abstractions)
1. `DomainError` - 96 edges
2. `AbstractUnitOfWork` - 93 edges
3. `log()` - 72 edges
4. `MessageBus` - 71 edges
5. `UserResponse` - 68 edges
6. `BaseSchema` - 67 edges
7. `Command` - 65 edges
8. `raise_http_from_domain()` - 63 edges
9. `User` - 49 edges
10. `EntityNotFoundError` - 48 edges

## Surprising Connections (you probably didn't know these)
- `Delete modal confirm-checkbox script (adds confirm=1, AJAX DELETE)` --semantically_similar_to--> `Keycloak FormAction SPI registration-terms-and-conditions`  [INFERRED] [semantically similar]
  backend/src/forum/interfaces/admin/templates/sqladmin/base.html → keycloak-spi/README.md
- `Login Theme Logo (meditating figure, leaf-tree emblem)` --semantically_similar_to--> `Forum Logo (meditating figure, leaf-tree emblem, circular green frame)`  [INFERRED] [semantically similar]
  themes/forum/login/resources/img/logo.jpg → frontend/src/assets/icons/logo.jpg
- `CQRS commands/handlers via MessageBus` --semantically_similar_to--> `MessageBus`  [INFERRED] [semantically similar]
  backend/README.md → README.md
- `Keycloak FormAction SPI registration-terms-and-conditions` --conceptually_related_to--> `Keycloak OIDC authentication (HttpOnly cookies, refresh)`  [INFERRED]
  keycloak-spi/README.md → README.md
- `Notification panel and badge (data-notify-*)` --implements--> `Notifications on replies and quotes`  [INFERRED]
  frontend/index.html → README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Admin delete-with-consent flow** — backend_src_forum_interfaces_admin_templates_sqladmin_base_delete_confirm_script, backend_src_forum_interfaces_admin_templates_sqladmin_modals_delete_modal_delete, backend_src_forum_interfaces_admin_templates_sqladmin_list_list_template, backend_src_forum_interfaces_admin_templates_sqladmin_details_details_template [EXTRACTED 1.00]
- **SQLAdmin pages extending layout.html** — backend_src_forum_interfaces_admin_templates_sqladmin_layout_layout_template, backend_src_forum_interfaces_admin_templates_sqladmin_list_list_template, backend_src_forum_interfaces_admin_templates_sqladmin_details_details_template, backend_src_forum_interfaces_admin_templates_sqladmin_create_create_template, backend_src_forum_interfaces_admin_templates_sqladmin_edit_edit_template, backend_src_forum_interfaces_admin_templates_sqladmin_error_error_template, backend_src_forum_interfaces_admin_templates_sqladmin_index_index_template [EXTRACTED 1.00]
- **User request pipeline (MessageBus -> UoW -> Repository)** — readme_user_request_flow, readme_messagebus, readme_unit_of_work, readme_repository_pattern, backend_readme_cqrs [EXTRACTED 1.00]

## Communities (137 total, 54 thin omitted)

### Community 0 - "Domain Errors & Topic Routers"
Cohesion: 0.05
Nodes (40): DomainError, ChatItemResponse, UserResponse, raise_http_from_domain(), create_topic(), get_categories(), get_category_by_id(), get_category_members() (+32 more)

### Community 1 - "Section/Category Repositories"
Cohesion: 0.03
Nodes (8): SQLAlchemyRepository, CategoryRepository, DirectChatRepository, DirectMessageRepository, PostRepository, SectionRepository, SupportTicketRepository, TopicRepository

### Community 2 - "API Response Schemas"
Cohesion: 0.04
Nodes (45): AuthSessionResponse, BaseSchema, AuthorResponse, CategoryDetailResponse, CreateCategoryRequest, CreateCategoryResponse, HomeResponse, LastPostResponse (+37 more)

### Community 3 - "test_acl.py"
Cohesion: 0.18
Nodes (26): CreateCategoryCommand, can_read_category(), _category(), _make_uow(), test_admin_sees_restricted_category(), test_category_acl_sees_all_topics_in_restricted(), test_category_plus_topic_acl_limits_to_topic_list(), test_create_category_admin_only() (+18 more)

### Community 4 - "ORM Models & Mixins"
Cohesion: 0.15
Nodes (17): Base, Category, CategoryUserAccess, TopicUserAccess, CreatedAtMixin, DescriptionMixin, IDMixin, IsActiveMixin (+9 more)

### Community 5 - "exceptions.py"
Cohesion: 0.07
Nodes (16): ChatAccessDeniedError, HandlerNotFoundError, InvalidMessageTypeError, InvalidQuoteError, MessageBusError, SelfChatForbiddenError, SuccessResponse, health_check() (+8 more)

### Community 6 - "ACL & User Handlers"
Cohesion: 0.06
Nodes (27): EntityNotFoundError, ChatMessageResponse, build_chat_message(), handle_ensure_user_command(), make_initials(), handle_get_chat_messages_command(), handle_get_or_create_direct_chat_command(), handle_send_direct_message_command() (+19 more)

### Community 7 - "Frontend App Bootstrap"
Cohesion: 0.07
Nodes (55): rulesSections, app, applyLoginNotice(), bindChatBubbleNode(), chatReadPending, clearCookie(), currentPath(), currentQuery() (+47 more)

### Community 8 - "Notifications Repo & Tests"
Cohesion: 0.06
Nodes (34): _notification_load_options(), TopicNotificationRepository, handle_get_my_chats_command(), handle_get_my_notifications_command(), handle_get_unread_chat_count_command(), handle_mark_notification_read_command(), _create_post_notifications(), _notify_if_needed() (+26 more)

### Community 9 - "Command Definitions"
Cohesion: 0.05
Nodes (32): Command, EchoTestCommand, GetCategoriesCommand, GetCategoryByIdCommand, GetHomeCommand, GetChatMessagesCommand, GetMyChatsCommand, GetOrCreateDirectChatCommand (+24 more)

### Community 10 - "handlers/topics.py"
Cohesion: 0.09
Nodes (17): NestedReplyForbiddenError, can_read_topic(), filter_visible_topics(), require_category_read(), require_topic_read(), require_topic_write(), handle_create_reply_command(), handle_create_topic_post_command() (+9 more)

### Community 12 - "Topic Views Tracking"
Cohesion: 0.16
Nodes (13): RecordTopicViewCommand, handle_record_topic_view_command(), _viewer_key(), test_cleanup_old_topic_views_core_batches(), factory(), test_cleanup_retention_one_deletes_yesterday(), factory(), test_handle_record_topic_view_guest_key() (+5 more)

### Community 13 - "Users Repository"
Cohesion: 0.07
Nodes (3): UserRepository, test_delete_stale_guests_batch_returns_rowcount(), test_promote_expire_all_is_sync()

### Community 14 - "assemblers.py"
Cohesion: 0.08
Nodes (24): Post, User, _avatar_endpoint(), build_author(), build_chat_item(), build_chat_last_message(), build_chat_messages_page(), build_chat_peer() (+16 more)

### Community 16 - "Rich Text & Emoji UI"
Cohesion: 0.12
Nodes (37): DEFAULT_RECENT, EMOJI_CATEGORIES, getEmojiPanelCategories(), getRecentEmojis(), pushRecentEmoji(), ALLOWED_TAGS, applyLink(), bindEmojiPanel() (+29 more)

### Community 17 - "pytest"
Cohesion: 0.05
Nodes (42): UpdateCategoryTitleCommand, CreateSectionCommand, UpdateSectionCommand, SectionTitleExistsError, _parse_bool(), build_section_response(), handle_create_section_command(), handle_get_sections_command() (+34 more)

### Community 18 - "FastAPI App & Admin Views"
Cohesion: 0.15
Nodes (11): BaseModelView, format_moscow_datetime(), format_moscow_datetime_detail(), CategoryAdmin, DirectChatAdmin, DirectMessageAdmin, TopicNotificationAdmin, PostAdmin (+3 more)

### Community 19 - "Guest Visit Tracking"
Cohesion: 0.11
Nodes (20): TrackGuestVisitCommand, _is_bot_user_agent(), _should_touch(), _make_request(), _make_uow(), test_bot_user_agent_detection(), test_cleanup_stale_guests_core_batches(), test_community_count_excludes_guests_contract() (+12 more)

### Community 20 - "App Configuration"
Cohesion: 0.04
Nodes (13): AdminConfig, Configuration, ContactConfig, CorsConfig, DatabaseConfig, DiscussionsConfig, ModeConfig, NotificationsCleanupConfig (+5 more)

### Community 21 - "Frontend HTML Templates"
Cohesion: 0.15
Nodes (34): accessPanelTemplate(), categorySectionBlock(), chatBubbleTemplate(), chatListItemTemplate(), chatPeerAvatar(), chatsPageTemplate(), contactTemplate(), escapeHtml() (+26 more)

### Community 23 - "Anti-Spam Guard"
Cohesion: 0.12
Nodes (13): RateLimitExceededError, check_message_interval(), check_message_limits(), check_posts_hourly_limit(), check_support_ticket_daily_limit(), check_topic_limits(), check_topics_daily_limit(), check_topics_window_limit() (+5 more)

### Community 24 - "handlers/visitors.py"
Cohesion: 0.16
Nodes (7): TrackGuestVisitResult, lifespan(), lookup_geo(), _create_guest_with_geo(), _geo_for_ip(), handle_track_guest_visit_command(), _touch_presence()

### Community 25 - "Keycloak Client & Lifespan"
Cohesion: 0.09
Nodes (6): auth_me(), _persist_user_from_tokens(), token_is_admin(), _user_info_from_token(), KeycloakClient, admin_uid_from_request_token()

### Community 27 - "Topic Title Editing"
Cohesion: 0.08
Nodes (19): UpdateTopicTitleCommand, CategoryAccessDeniedError, EditWindowExpiredError, TopicAccessDeniedError, TopicTitleExistsError, can_edit_topic_title(), handle_update_topic_title_command(), _make_uow() (+11 more)

### Community 28 - "AbstractUnitOfWork"
Cohesion: 0.07
Nodes (14): CategoryTitleExistsError, filter_visible_categories(), build_home_response(), _build_section_with_categories(), handle_create_category_command(), handle_get_categories_command(), handle_get_category_by_id_command(), handle_get_home_command() (+6 more)

### Community 30 - "OIDC Login Callback"
Cohesion: 0.11
Nodes (10): auth_start(), _denied_login_logout_redirect(), _frontend_post_logout_url(), login_callback(), logout(), _redirect_after_login(), _require_token_trio(), build_post_login_url() (+2 more)

### Community 31 - "Auth Cookies"
Cohesion: 0.13
Nodes (6): clear_auth_cookies(), clear_login_notice_cookie(), refresh_session_if_needed(), set_auth_cookies(), set_login_notice_cookie(), set_post_login_next_cookie()

### Community 32 - "Message Body Sanitizing"
Cohesion: 0.14
Nodes (16): _attribute_filter(), prepare_message_body(), sanitize_message_body(), strip_message_tags(), test_allowed_tags_kept(), test_empty_after_sanitize_raises(), test_foreign_span_class_stripped(), test_javascript_and_images_removed() (+8 more)

### Community 33 - "User Registration & Deletion"
Cohesion: 0.10
Nodes (18): EnsureUserCommand, AccountDeletedError, RegistrationDeniedError, UserAdmin, _assert_registration_not_banned(), merge_guest_on_login(), anonymize_user(), _make_user() (+10 more)

### Community 34 - "routers/topics.py"
Cohesion: 0.11
Nodes (9): ClosedUpdateRequest, MembersUpdateRequest, VisibilityUpdateRequest, get_home(), get_topic_by_id(), get_forum_admin(), new_anon_id(), read_anon_id() (+1 more)

### Community 35 - "Client IP Extraction"
Cohesion: 0.20
Nodes (11): extract_client_ip(), _fetch_egress_public_ip(), is_public_ip(), resolve_client_ip(), _request(), test_extract_falls_back_to_peer(), test_extract_prefers_forwarded_for(), test_is_public_ip() (+3 more)

### Community 36 - "CI Workflow"
Cohesion: 0.09
Nodes (22): concurrency, cancel-in-progress, group, runs-on, steps, timeout-minutes, DEPLOY_PATH, jobs (+14 more)

### Community 38 - "test_topic_closed.py"
Cohesion: 0.17
Nodes (14): TopicClosedError, handle_set_topic_closed_command(), handle_create_topic_command(), _require_body(), _require_title(), _category(), _make_uow(), test_create_closed_topic_as_admin() (+6 more)

### Community 39 - "handlers/acl.py"
Cohesion: 0.14
Nodes (12): PermissionDeniedError, AccessMemberResponse, require_admin(), handle_get_category_members_command(), handle_get_topic_members_command(), handle_search_users_command(), handle_set_category_members_command(), handle_set_category_visibility_command() (+4 more)

### Community 41 - "ACL Commands"
Cohesion: 0.10
Nodes (9): CreateRestrictedTopicCommand, GetCategoryMembersCommand, GetTopicMembersCommand, SearchUsersCommand, SetCategoryMembersCommand, SetCategoryVisibilityCommand, SetTopicClosedCommand, SetTopicMembersCommand (+1 more)

### Community 42 - "Frontend Form Handlers"
Cohesion: 0.23
Nodes (20): changeRootsPage(), collapseReplies(), handleChatSubmit(), handleForumSubmit(), handleNewCategorySubmit(), handleNewSectionSubmit(), handleTopicClick(), handleTopicSubmit() (+12 more)

### Community 46 - "TopicViewRepository"
Cohesion: 0.14
Nodes (4): TopicViewRepository, test_delete_older_than_batch_returns_rowcount(), test_record_daily_view_increments_on_insert(), test_record_daily_view_skips_on_conflict()

### Community 47 - "Frontend API Clients"
Cohesion: 0.17
Nodes (11): API_BASE_URL, authApi, chatsApi, formatDateTime(), mapChatItem(), mapLastMessage(), mapMessage(), mapPeer() (+3 more)

### Community 48 - "routers/users.py"
Cohesion: 0.15
Nodes (5): PublicUserProfileResponse, UserProfileResponse, get_public_user_profile(), get_user_avatar(), upload_current_user_avatar()

### Community 49 - "Compose Dev Services"
Cohesion: 0.12
Nodes (16): PGADMIN_DEFAULT_EMAIL, PGADMIN_DEFAULT_PASSWORD, command, depends_on, image, ports, environment, image (+8 more)

### Community 50 - "Repository Errors"
Cohesion: 0.16
Nodes (3): DuplicateEntityError, EntityNotFoundError, RepositoryError

### Community 51 - "Compose Keycloak Env"
Cohesion: 0.13
Nodes (15): KC_DB_PASSWORD, KC_DB_SCHEMA, KC_DB_URL, KC_DB_USERNAME, KC_FEATURES, KC_HOSTNAME, KC_HOSTNAME_PORT, KC_HOSTNAME_STRICT (+7 more)

### Community 52 - "get-docker.sh"
Cohesion: 0.31
Nodes (14): check_forked(), command_exists(), deprecation_notice(), do_install(), echo_docker_as_nonroot(), get_distribution(), is_darwin(), is_dry_run() (+6 more)

### Community 55 - "Compose Dev Service Fields"
Cohesion: 0.16
Nodes (14): command, env_file, environment, image, ports, volumes, FORUM_DB_DATABASE, FORUM_DB_USER (+6 more)

### Community 56 - "Prod Keycloak Env"
Cohesion: 0.14
Nodes (14): KC_DB_PASSWORD, KC_DB_SCHEMA, KC_DB_URL, KC_DB_USERNAME, KC_FEATURES, KC_HOSTNAME, KC_HOSTNAME_STRICT, KC_HOSTNAME_STRICT_HTTPS (+6 more)

### Community 57 - "Category Summaries"
Cohesion: 0.20
Nodes (6): CategoryResponse, build_category_response(), build_section_detail(), _category_core_fields(), _summaries_from_repo(), _topic_based_category_summary()

### Community 60 - "Prod App Networks"
Cohesion: 0.18
Nodes (10): external, name, name, networks, forum_public_net, services, volumes, alembic_versions (+2 more)

### Community 61 - "Prod App Dependencies"
Cohesion: 0.20
Nodes (11): depends_on, condition, db, redis, condition, taskiq-worker, command, depends_on (+3 more)

### Community 62 - "Prod Keycloak DB"
Cohesion: 0.18
Nodes (11): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, env_file, environment, image, networks, ports (+3 more)

### Community 63 - "Forum API Adapter"
Cohesion: 0.29
Nodes (8): formatDateTime(), forumApi, mapCategoryRow(), mapPaginatedPosts(), mapPost(), mapQuotedPost(), mapSectionWithCategories(), mapTopicRow()

### Community 66 - "SQLAdmin Macros"
Cohesion: 0.22
Nodes (10): display_menu macro, menu_category macro, menu_item macro, render_field macro, render_form_fields macro, sqladmin create.html (Add model form), sqladmin edit.html (Edit model form), sqladmin error.html (+2 more)

### Community 67 - "Topic Views Cleanup Task"
Cohesion: 0.20
Nodes (4): cleanup_old_topic_views(), cleanup_old_topic_views_core(), TopicViewsCleanupResult, moscow_today()

### Community 68 - "Compose Dev Deps"
Cohesion: 0.22
Nodes (10): depends_on, env_file, extra_hosts, ports, condition, db, redis, condition (+2 more)

### Community 69 - "Frontend Draft ACL Forms"
Cohesion: 0.33
Nodes (10): draftAclHosts(), escapeText(), findDraftAclForm(), getDraftMemberUids(), handleForumClick(), loadAclPanel(), renderMemberChips(), runAclSearch() (+2 more)

### Community 70 - "Registration Terms Docs"
Cohesion: 0.25
Nodes (6): Forum backend (FastAPI + UoW + MessageBus CQRS + Taskiq + Alembic), themes/forum/login/register.ftl termsAccepted checkbox, Keycloak FormAction SPI registration-terms-and-conditions, find_execution_id(), enable-registration-terms.sh script, Forum (project overview)

### Community 75 - "General Logging Config"
Cohesion: 0.22
Nodes (4): Configuration, ExternalLogsMonitoringConfig, LogLevel, LogLevelConfig

### Community 76 - "Compose Dev Builds"
Cohesion: 0.28
Nodes (9): build, context, dockerfile, taskiq-worker, build, build, command, env_file (+1 more)

### Community 77 - "Compose Dev Volumes"
Cohesion: 0.44
Nodes (9): volumes, volumes, volumes, volumes, volumes, read_only, source, target (+1 more)

### Community 78 - "Prod App Service A"
Cohesion: 0.22
Nodes (9): command, env_file, image, networks, ports, pull_policy, restart, volumes (+1 more)

### Community 79 - "Prod App Service B"
Cohesion: 0.22
Nodes (9): command, env_file, image, networks, ports, pull_policy, restart, volumes (+1 more)

### Community 80 - "Compose Dev Healthchecks"
Cohesion: 0.53
Nodes (9): healthcheck, interval, retries, start_period, test, timeout, healthcheck, healthcheck (+1 more)

### Community 81 - "Compose Dev Resources"
Cohesion: 0.22
Nodes (9): resources, deploy, env_file, image, ports, restart, memory, limits (+1 more)

### Community 82 - "Prod Keycloak Networks"
Cohesion: 0.22
Nodes (8): external, name, name, networks, forum_public_net, services, volumes, keycloak_pg_data

### Community 83 - "Prod Keycloak Postgres"
Cohesion: 0.22
Nodes (9): keycloak-postgres, command, depends_on, image, networks, ports, condition, restart (+1 more)

### Community 85 - "Prod Taskiq Services"
Cohesion: 0.25
Nodes (8): taskiq-worker, taskiq-scheduler, command, depends_on, env_file, networks, restart, condition

### Community 86 - "Prod App Service C"
Cohesion: 0.25
Nodes (8): command, depends_on, image, networks, ports, pull_policy, restart, frontend

### Community 89 - "Sections Router"
Cohesion: 0.29
Nodes (3): SectionResponse, get_section_by_id(), get_sections()

### Community 90 - "Stale Guests Cleanup Task"
Cohesion: 0.29
Nodes (3): cleanup_stale_guests(), cleanup_stale_guests_core(), GuestsCleanupResult

### Community 91 - "Prod App Volumes"
Cohesion: 0.57
Nodes (7): volumes, volumes, volumes, volumes, source, target, type

### Community 92 - "Prod DB Environment"
Cohesion: 0.29
Nodes (7): environment, FORUM_DB_DATABASE, FORUM_DB_USER, FORUM_TEST_DB_DATABASE, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER

### Community 93 - "Prod App Healthchecks"
Cohesion: 0.43
Nodes (7): healthcheck, interval, retries, start_period, test, timeout, healthcheck

### Community 94 - "Compose Dev Keycloak DB"
Cohesion: 0.29
Nodes (7): keycloak-postgres, command, depends_on, image, ports, condition, keycloak

### Community 95 - "Compose Dev Taskiq"
Cohesion: 0.29
Nodes (7): taskiq-worker, taskiq-scheduler, command, depends_on, env_file, restart, condition

### Community 96 - "Prod Keycloak Healthcheck"
Cohesion: 0.48
Nodes (7): interval, retries, start_period, test, timeout, healthcheck, healthcheck

### Community 97 - "Frontend Shell Docs"
Cohesion: 0.29
Nodes (7): Frontend index.html app shell (header, nav, notify panel, #app, footer), Chats nav link with unread badge (data-chats-badge), Login link /api/auth/start, src/services/forum-api.js (single API adapter replacing mocks), Frontend SPA (src/{data,services,ui,styles}, hash routing), Keycloak OIDC authentication (HttpOnly cookies, refresh), Personal 1-on-1 chats with viewport read marking

### Community 99 - "Admin Panel Docs"
Cohesion: 0.33
Nodes (6): SQLAdmin admin panel (/admin, Keycloak role FORUM_ADMIN_ROLE), nh3 (HTML sanitizer), Backend Python requirements, sqladmin==0.20.1, sqladmin base.html template, sqladmin login.html (Keycloak redirect login)

### Community 100 - "Taskiq & Notifications Docs"
Cohesion: 0.33
Nodes (5): Taskiq task queue (service_layer/tasks), taskiq==0.11.18 / taskiq-redis, Notification panel and badge (data-notify-*), Background task flow (TaskIQ Scheduler -> Worker -> Service Task), Notifications on replies and quotes

### Community 101 - "Admin Delete Consent Flow"
Cohesion: 0.40
Nodes (6): Delete modal confirm-checkbox script (adds confirm=1, AJAX DELETE), sqladmin details.html (object detail view), sqladmin list.html (list view, export, search, pagination, actions), Delete confirmation modal (#modal-delete with delete_warning and consent checkbox), Details custom action confirmation modal, List custom action confirmation modal

### Community 103 - "Prod App Builds"
Cohesion: 0.60
Nodes (6): build, context, dockerfile, pull, build, build

### Community 104 - "Compose Dev Misc Service"
Cohesion: 0.33
Nodes (6): command, env_file, image, ports, volumes, redis

### Community 105 - "Prod API Service"
Cohesion: 0.40
Nodes (5): env_file, networks, ports, restart, api

### Community 106 - "Prod Keycloak Volumes"
Cohesion: 0.40
Nodes (5): volumes, read_only, source, target, type

### Community 109 - "Prod Keycloak Limits"
Cohesion: 0.50
Nodes (4): resources, deploy, memory, limits

## Knowledge Gaps
- **14 isolated node(s):** `forum.keycloak:forum-registration-terms`, `Forum Logo (meditating figure, leaf-tree emblem, circular green frame)`, `Login Theme Logo (meditating figure, leaf-tree emblem)`, `Contact Portrait Photo (man in blue blazer, autumn park)`, `Logout Icon (arrow exiting door outline)` (+9 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1086 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DomainError` connect `Domain Errors & Topic Routers` to `Message Body Sanitizing`, `User Registration & Deletion`, `routers/topics.py`, `test_acl.py`, `exceptions.py`, `ACL & User Handlers`, `handlers/acl.py`, `test_topic_closed.py`, `Support Ticket Schema`, `handlers/topics.py`, `routers/users.py`, `pytest`, `Anti-Spam Guard`, `Topic Title Editing`, `AbstractUnitOfWork`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 45 inferred relationships involving `DomainError` (e.g. with `raise_http_from_domain()` and `create_topic()`) actually correct?**
  _`DomainError` has 45 INFERRED edges - model-reasoned connections that need verification._
- **What connects `forum.keycloak:forum-registration-terms`, `Forum Logo (meditating figure, leaf-tree emblem, circular green frame)`, `Login Theme Logo (meditating figure, leaf-tree emblem)` to the rest of the system?**
  _14 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Domain Errors & Topic Routers` be split into smaller, more focused modules?**
  _Cohesion score 0.047619047619047616 - nodes in this community are weakly interconnected._
- **Why does `SQLAlchemyRepository` connect `Section/Category Repositories` to `ID`, `Repository Init`, `Notifications Repo & Tests`, `T`, `Users Repository`, `.get_by_id`, `Repository Errors`, `AbstractRepository`, `Direct Chats Repository`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `log()` (e.g. with `async_wrapper()` and `sync_wrapper()`) actually correct?**
  _`log()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Section/Category Repositories` be split into smaller, more focused modules?**
  _Cohesion score 0.027670527670527672 - nodes in this community are weakly interconnected._