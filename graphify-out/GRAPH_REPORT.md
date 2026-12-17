# Graph Report - Forum  (2026-12-17)

## Corpus Check
- 4 files · ~79,116 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 2530 nodes · 6590 edges · 153 communities (92 shown, 61 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 429 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Keycloak Registration Terms SPI
- API Response Schemas
- pytest
- Domain Errors & Topic Routers (2)
- Domain Errors & Topic Routers (3)
- logger.py
- DatabaseConfig
- ContactConfig
- DiscussionsConfig
- ACL Commands (2)
- Post Counting Queries
- Topic Title Editing
- T
- Users Repository
- Topic Views Tracking
- AbstractUnitOfWork (2)
- ORM Models & Mixins
- FastAPI App & Admin Views
- assemblers.py
- Section/Category Repositories
- routers/users.py
- forum/config.py
- Content ACL Repository
- Guest Visit Tracking
- Keycloak Client & Lifespan
- Section/Category Repositories (2)
- ACL Commands
- User Registration & Deletion
- .commit
- Topic Title Editing (2)
- Domain Errors & Topic Routers
- UUID
- Unit of Work Session
- Section/Category Repositories (3)
- SQLAdmin Setup
- Keycloak Config
- Section/Category Repositories (4)
- assemblers.py (2)
- Anti-Spam Guard
- Repository Errors
- Command Definitions
- Guest Visit Tracking (2)
- Command Definitions (2)
- Command Definitions (3)
- commands/users.py
- forum/config.py (2)
- Domain Errors & Topic Routers (5)
- Command Definitions (4)
- Domain Events
- Admin Keycloak Auth
- AbstractUnitOfWork (3)
- Topic Views Cleanup Task
- Notifications Repo & Tests
- Domain Errors & Topic Routers (6)
- Support Ticket Schema
- General Logging Config
- Direct Chats Repository
- Command Definitions (5)
- Keycloak Client & Lifespan (2)
- User
- handlers/categories.py
- API Response Schemas (2)
- Guest Visit Tracking (3)
- AbstractUnitOfWork
- OIDC Login Callback
- Domain Errors & Topic Routers (4)
- test_acl.py
- User Registration & Deletion (2)
- OIDC Login Callback (2)
- Deleted Account Login
- example_background_task
- Rich Text & Emoji UI
- cleanup_stale_guests
- test_community_count_excludes_guests_contract
- Frontend HTML Templates
- Auth Cookies
- Client IP Extraction
- .commit (2)
- Frontend Draft ACL Forms
- Frontend API Clients
- Frontend App Bootstrap
- Frontend Form Handlers
- Forum API Adapter
- Default Section Script
- utc_now_naive
- Compose Dev Keycloak DB
- Compose Dev Taskiq
- Prod Keycloak Healthcheck
- Prod App Builds
- Compose Dev Misc Service
- Prod API Service
- Prod Keycloak Volumes
- Prod Keycloak Limits
- Frontend Mock Data
- App Start Script
- Test DB Script
- Scheduler Script
- Worker Script
- CLAUDE.md
- Keycloak SPI Maven
- CI Workflow
- Compose Dev Services
- Compose Keycloak Env
- get-docker.sh
- Compose Dev Service Fields
- Prod Keycloak Env
- Prod App Networks
- Prod App Dependencies
- Prod Keycloak DB
- Compose Dev Deps
- Registration Terms Docs
- Compose Dev Builds
- Compose Dev Volumes
- Prod App Service A
- Prod App Service B
- Compose Dev Healthchecks
- Compose Dev Resources
- Prod Keycloak Networks
- Prod Keycloak Postgres
- Prod Taskiq Services
- Prod App Service C
- Prod App Volumes
- Prod DB Environment
- Prod App Healthchecks
- Frontend Shell Docs
- Architecture Docs (CQRS/UoW)
- Admin Panel Docs
- Taskiq & Notifications Docs
- Admin Delete Consent Flow
- Forum Logos
- Contact Photo
- Logout Icon
- SQLAdmin Macros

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

## Communities (153 total, 61 thin omitted)

### Community 0 - "API Response Schemas"
Cohesion: 0.05
Nodes (33): AuthSessionResponse, BaseSchema, AuthorResponse, CategoryDetailResponse, CategoryResponse, CreateCategoryRequest, CreateCategoryResponse, HomeResponse (+25 more)

### Community 1 - "pytest"
Cohesion: 0.06
Nodes (40): CreateSectionCommand, UpdateSectionCommand, SectionTitleExistsError, handle_create_section_command(), _make_uow(), build_section_response(), handle_update_section_command(), _section() (+32 more)

### Community 10 - "Domain Errors & Topic Routers (2)"
Cohesion: 0.06
Nodes (14): UpdateCategoryTitleRequest, UpdateCategoryTitleResponse, AccessMemberResponse, MembersUpdateRequest, VisibilityUpdateRequest, get_category_by_id(), create_topic(), get_home() (+6 more)

### Community 11 - "Domain Errors & Topic Routers (3)"
Cohesion: 0.07
Nodes (17): DomainError, ChatItemResponse, ClosedUpdateRequest, get_or_create_direct_chat(), send_chat_message(), get_chat_messages(), mark_chat_messages_visible(), get_post_replies() (+9 more)

### Community 13 - "Post Counting Queries"
Cohesion: 0.07
Nodes (7): PostRepository, Post, build_category_response(), build_last_post(), build_topic_summary(), _post_load_options(), _category_core_fields()

### Community 14 - "Topic Title Editing"
Cohesion: 0.07
Nodes (11): CategoryAccessDeniedError, CategoryTitleExistsError, EditWindowExpiredError, HandlerNotFoundError, InvalidMessageTypeError, InvalidQuoteError, MessageBusError, NestedReplyForbiddenError (+3 more)

### Community 18 - "Topic Views Tracking"
Cohesion: 0.08
Nodes (15): TopicViewRepository, _viewer_key(), test_cleanup_old_topic_views_core_batches(), factory(), test_cleanup_retention_one_deletes_yesterday(), factory(), test_delete_older_than_batch_returns_rowcount(), test_handle_record_topic_view_guest_key() (+7 more)

### Community 19 - "AbstractUnitOfWork (2)"
Cohesion: 0.09
Nodes (17): EntityNotFoundError, _member_response(), handle_get_or_create_direct_chat_command(), handle_create_category_command(), handle_dismiss_notification_command(), handle_update_category_title_command(), require_admin(), handle_get_category_members_command() (+9 more)

### Community 2 - "ORM Models & Mixins"
Cohesion: 0.14
Nodes (20): Base, Category, DirectMessage, CategoryUserAccess, TopicUserAccess, CreatedAtMixin, DescriptionMixin, IDMixin (+12 more)

### Community 21 - "FastAPI App & Admin Views"
Cohesion: 0.13
Nodes (13): BaseModelView, CategoryAdmin, DirectChatAdmin, DirectMessageAdmin, TopicNotificationAdmin, PostAdmin, SectionAdmin, SupportTicketAdmin (+5 more)

### Community 23 - "assemblers.py"
Cohesion: 0.09
Nodes (16): ChatMessageResponse, ChatMessagesPageResponse, PaginatedPostsResponse, CategoryBriefResponse, TopicDetailResponse, build_chat_item(), build_chat_last_message(), build_chat_message() (+8 more)

### Community 25 - "routers/users.py"
Cohesion: 0.10
Nodes (12): ChangePasswordUrlResponse, PublicUserProfileResponse, UpdateUserProfileRequest, UserProfileResponse, UserResponse, get_public_user_profile(), get_user_avatar(), delete_current_user_avatar() (+4 more)

### Community 26 - "forum/config.py"
Cohesion: 0.07
Nodes (10): AdminConfig, Configuration, CorsConfig, ModeConfig, NotificationsCleanupConfig, RedisConfig, SupportConfig, TestDatabaseConfig (+2 more)

### Community 28 - "Guest Visit Tracking"
Cohesion: 0.14
Nodes (17): TrackGuestVisitCommand, handle_track_guest_visit_command(), _is_bot_user_agent(), _should_touch(), _make_uow(), test_bot_user_agent_detection(), test_delete_stale_guests_batch_returns_rowcount(), test_no_double_count_after_promote_logic() (+9 more)

### Community 29 - "Keycloak Client & Lifespan"
Cohesion: 0.09
Nodes (5): KeycloakClient, get_change_password_url(), get_keycloak_client(), lifespan(), token_is_admin()

### Community 31 - "ACL Commands"
Cohesion: 0.09
Nodes (8): CreateRestrictedTopicCommand, GetTopicMembersCommand, SearchUsersCommand, SetCategoryMembersCommand, SetTopicClosedCommand, SetTopicMembersCommand, EchoTestCommand, CreateSupportTicketCommand

### Community 32 - "User Registration & Deletion"
Cohesion: 0.17
Nodes (13): EnsureUserCommand, AccountDeletedError, RegistrationDeniedError, merge_guest_on_login(), seed_test_data(), _assert_registration_not_banned(), test_base_delete_model_requires_confirm(), test_merge_blocks_banned_email() (+5 more)

### Community 33 - ".commit"
Cohesion: 0.18
Nodes (14): TopicClosedError, handle_create_topic_command(), require_topic_write(), _uid(), handle_set_topic_closed_command(), _require_title(), _category(), _make_uow() (+6 more)

### Community 36 - "Topic Title Editing (2)"
Cohesion: 0.26
Nodes (15): UpdateTopicTitleCommand, _uid(), handle_update_topic_title_command(), can_edit_topic_title(), _make_uow(), test_can_edit_topic_title_after_window(), test_can_edit_topic_title_rejects_non_author(), test_can_edit_topic_title_within_window() (+7 more)

### Community 4 - "Domain Errors & Topic Routers"
Cohesion: 0.07
Nodes (17): SuccessResponse, MessageBus, get_message_bus(), get_topic_posts(), get_section_by_id(), clear_notifications(), mark_notification_read(), get_current_user() (+9 more)

### Community 49 - "assemblers.py (2)"
Cohesion: 0.14
Nodes (6): ChatAccessDeniedError, handle_send_direct_message_command(), handle_get_chat_messages_command(), _require_body(), _require_body(), prepare_message_body()

### Community 5 - "Anti-Spam Guard"
Cohesion: 0.06
Nodes (22): RateLimitExceededError, AbstractUnitOfWork, handle_get_post_replies_command(), _paginated_posts(), build_post_item(), handle_create_reply_command(), handle_create_topic_post_command(), handle_update_post_command() (+14 more)

### Community 54 - "Repository Errors"
Cohesion: 0.16
Nodes (3): DuplicateEntityError, EntityNotFoundError, RepositoryError

### Community 55 - "Command Definitions"
Cohesion: 0.16
Nodes (7): SetCategoryVisibilityCommand, SetTopicVisibilityCommand, GetSectionByIdCommand, CreateTopicCommand, GetTopicByIdCommand, GetTopicsCommand, RecordTopicViewCommand

### Community 56 - "Guest Visit Tracking (2)"
Cohesion: 0.19
Nodes (5): TrackGuestVisitResult, lookup_geo(), _create_guest_with_geo(), _geo_for_ip(), _touch_presence()

### Community 57 - "Command Definitions (2)"
Cohesion: 0.18
Nodes (7): Command, CreateCategoryCommand, GetCategoriesCommand, GetCategoryByIdCommand, GetHomeCommand, UpdateCategoryTitleCommand, GetSectionsCommand

### Community 60 - "Command Definitions (3)"
Cohesion: 0.14
Nodes (6): ClearNotificationsCommand, DismissNotificationCommand, GetMyNotificationsCommand, GetUnreadChatCountCommand, MarkChatMessagesVisibleCommand, MarkNotificationReadCommand

### Community 61 - "commands/users.py"
Cohesion: 0.14
Nodes (6): DeleteUserAvatarCommand, GetCurrentUserProfileCommand, GetPublicUserProfileCommand, GetUserAvatarCommand, UpdateUserProfileCommand, UploadUserAvatarCommand

### Community 65 - "Domain Errors & Topic Routers (5)"
Cohesion: 0.17
Nodes (5): CreatePostRequest, PostItemResponse, create_reply(), update_post(), create_topic_post()

### Community 66 - "Command Definitions (4)"
Cohesion: 0.17
Nodes (5): CreateReplyCommand, CreateTopicPostCommand, GetPostRepliesCommand, GetTopicPostsCommand, UpdatePostCommand

### Community 69 - "AbstractUnitOfWork (3)"
Cohesion: 0.24
Nodes (4): PermissionDeniedError, handle_create_support_ticket_command(), _require_non_empty(), _validate_guest_email()

### Community 77 - "Topic Views Cleanup Task"
Cohesion: 0.20
Nodes (4): TopicViewsCleanupResult, cleanup_old_topic_views_core(), cleanup_old_topic_views(), moscow_today()

### Community 8 - "Notifications Repo & Tests"
Cohesion: 0.10
Nodes (30): GetMyChatsCommand, CleanupResult, cleanup_inactive_notifications_core(), _uid(), handle_get_my_chats_command(), _create_post_notifications(), _notify_if_needed(), cleanup_inactive_notifications() (+22 more)

### Community 81 - "Domain Errors & Topic Routers (6)"
Cohesion: 0.22
Nodes (4): CreateSectionRequest, CreateSectionResponse, create_category(), create_section()

### Community 84 - "General Logging Config"
Cohesion: 0.22
Nodes (4): Configuration, ExternalLogsMonitoringConfig, LogLevelConfig, LogLevel

### Community 9 - "Direct Chats Repository"
Cohesion: 0.06
Nodes (4): DirectChatRepository, DirectMessageRepository, DirectChat, normalize_pair()

### Community 93 - "Command Definitions (5)"
Cohesion: 0.25
Nodes (3): GetChatMessagesCommand, GetOrCreateDirectChatCommand, SendDirectMessageCommand

### Community 51 - "Keycloak Client & Lifespan (2)"
Cohesion: 0.15
Nodes (4): auth_me(), ensure_user_command_from_keycloak(), _persist_user_from_tokens(), _user_info_from_token()

### Community 35 - "User"
Cohesion: 0.15
Nodes (12): build_author(), build_chat_peer(), build_public_user_profile_response(), build_topic_notification_item(), admin_uid_from_request_token(), build_user_profile_response(), build_user_response(), _resolve_avatar_url() (+4 more)

### Community 7 - "handlers/categories.py"
Cohesion: 0.08
Nodes (17): require_category_read(), handle_get_category_by_id_command(), _topic_based_category_summary(), handle_get_topic_posts_command(), build_section_detail(), _build_section_with_categories(), handle_get_section_by_id_command(), require_topic_read() (+9 more)

### Community 3 - "AbstractUnitOfWork"
Cohesion: 0.06
Nodes (20): handle_get_home_command(), handle_mark_chat_messages_visible_command(), handle_get_public_user_profile_command(), handle_clear_notifications_command(), handle_mark_notification_read_command(), _build_notification_item(), handle_get_my_notifications_command(), handle_get_unread_chat_count_command() (+12 more)

### Community 34 - "OIDC Login Callback"
Cohesion: 0.11
Nodes (10): auth_start(), _denied_login_logout_redirect(), login_callback(), logout(), _redirect_after_login(), _frontend_post_logout_url(), _require_token_trio(), build_post_login_url() (+2 more)

### Community 52 - "Domain Errors & Topic Routers (4)"
Cohesion: 0.14
Nodes (8): get_topic_by_id(), new_anon_id(), read_anon_id(), set_anon_cookie(), _make_request(), test_new_anon_id_is_uuid_string(), test_read_anon_id_normalizes_case(), test_read_anon_id_rejects_invalid()

### Community 20 - "test_acl.py"
Cohesion: 0.18
Nodes (26): _uid(), can_read_category(), can_read_topic(), _category(), _make_uow(), test_admin_sees_restricted_category(), test_category_acl_sees_all_topics_in_restricted(), test_category_plus_topic_acl_limits_to_topic_list() (+18 more)

### Community 76 - "User Registration & Deletion (2)"
Cohesion: 0.24
Nodes (5): _make_user(), anonymize_user(), test_anonymize_user_keeps_email_and_ip(), test_public_display_name_for_deleted(), test_user_admin_delete_anonymizes()

### Community 12 - "Rich Text & Emoji UI"
Cohesion: 0.10
Nodes (41): getEmojiPanelCategories(), getRecentEmojis(), pushRecentEmoji(), applyLink(), bindEmojiPanel(), bindToolbar(), clearEditor(), closestAnchor() (+33 more)

### Community 22 - "Frontend HTML Templates"
Cohesion: 0.15
Nodes (35): renderRoots(), accessPanelTemplate(), categorySectionBlock(), chatBubbleTemplate(), chatListItemTemplate(), chatPeerAvatar(), chatsPageTemplate(), contactTemplate() (+27 more)

### Community 37 - "Auth Cookies"
Cohesion: 0.14
Nodes (6): clear_auth_cookies(), clear_login_notice_cookie(), refresh_session_if_needed(), set_auth_cookies(), set_login_notice_cookie(), set_post_login_next_cookie()

### Community 38 - "Client IP Extraction"
Cohesion: 0.17
Nodes (11): extract_client_ip(), _fetch_egress_public_ip(), is_public_ip(), resolve_client_ip(), _request(), test_extract_falls_back_to_peer(), test_extract_prefers_forwarded_for(), test_is_public_ip() (+3 more)

### Community 41 - ".commit (2)"
Cohesion: 0.14
Nodes (15): _attribute_filter(), sanitize_message_body(), strip_message_tags(), test_allowed_tags_kept(), test_empty_after_sanitize_raises(), test_foreign_span_class_stripped(), test_javascript_and_images_removed(), test_max_length_after_sanitize() (+7 more)

### Community 46 - "Frontend Draft ACL Forms"
Cohesion: 0.18
Nodes (19): draftAclHosts(), escapeText(), findDraftAclForm(), getDraftMemberUids(), handleForumClick(), handleForumSubmit(), handleNewCategorySubmit(), handleNewSectionSubmit() (+11 more)

### Community 50 - "Frontend API Clients"
Cohesion: 0.17
Nodes (11): formatDateTime(), mapChatItem(), mapLastMessage(), mapMessage(), mapPeer(), formatDateTime(), mapNotification(), API_BASE_URL (+3 more)

### Community 6 - "Frontend App Bootstrap"
Cohesion: 0.07
Nodes (50): applyLoginNotice(), bindChatBubbleNode(), clearCookie(), currentPath(), currentQuery(), flushVisibleChatReads(), formatBadgeCount(), handleChatSubmit() (+42 more)

### Community 73 - "Frontend Form Handlers"
Cohesion: 0.25
Nodes (11): changeRootsPage(), collapseReplies(), focusPostFromJump(), handleTopicClick(), handleTopicSubmit(), loadReplies(), quoteFromPostEl(), renderQuotedBlock() (+3 more)

### Community 74 - "Forum API Adapter"
Cohesion: 0.29
Nodes (8): formatDateTime(), mapCategoryRow(), mapPaginatedPosts(), mapPost(), mapQuotedPost(), mapSectionWithCategories(), mapTopicRow(), forumApi

### Community 100 - "Compose Dev Keycloak DB"
Cohesion: 0.29
Nodes (7): keycloak-postgres, command, depends_on, image, ports, condition, keycloak

### Community 101 - "Compose Dev Taskiq"
Cohesion: 0.29
Nodes (7): taskiq-worker, taskiq-scheduler, command, depends_on, env_file, restart, condition

### Community 102 - "Prod Keycloak Healthcheck"
Cohesion: 0.48
Nodes (7): interval, retries, start_period, test, timeout, healthcheck, healthcheck

### Community 111 - "Prod App Builds"
Cohesion: 0.60
Nodes (6): build, context, dockerfile, pull, build, build

### Community 112 - "Compose Dev Misc Service"
Cohesion: 0.33
Nodes (6): command, env_file, image, ports, volumes, redis

### Community 115 - "Prod API Service"
Cohesion: 0.40
Nodes (5): env_file, networks, ports, restart, api

### Community 116 - "Prod Keycloak Volumes"
Cohesion: 0.40
Nodes (5): volumes, read_only, source, target, type

### Community 120 - "Prod Keycloak Limits"
Cohesion: 0.50
Nodes (4): resources, deploy, memory, limits

### Community 39 - "CI Workflow"
Cohesion: 0.09
Nodes (22): concurrency, cancel-in-progress, group, runs-on, steps, timeout-minutes, DEPLOY_PATH, jobs (+14 more)

### Community 53 - "Compose Dev Services"
Cohesion: 0.12
Nodes (16): PGADMIN_DEFAULT_EMAIL, PGADMIN_DEFAULT_PASSWORD, command, depends_on, image, ports, environment, image (+8 more)

### Community 58 - "Compose Keycloak Env"
Cohesion: 0.13
Nodes (15): KC_DB_PASSWORD, KC_DB_SCHEMA, KC_DB_URL, KC_DB_USERNAME, KC_FEATURES, KC_HOSTNAME, KC_HOSTNAME_PORT, KC_HOSTNAME_STRICT (+7 more)

### Community 59 - "get-docker.sh"
Cohesion: 0.31
Nodes (14): check_forked(), command_exists(), deprecation_notice(), do_install(), echo_docker_as_nonroot(), get_distribution(), is_darwin(), is_dry_run() (+6 more)

### Community 63 - "Compose Dev Service Fields"
Cohesion: 0.16
Nodes (14): command, env_file, environment, image, ports, volumes, FORUM_DB_DATABASE, FORUM_DB_USER (+6 more)

### Community 64 - "Prod Keycloak Env"
Cohesion: 0.14
Nodes (14): KC_DB_PASSWORD, KC_DB_SCHEMA, KC_DB_URL, KC_DB_USERNAME, KC_FEATURES, KC_HOSTNAME, KC_HOSTNAME_STRICT, KC_HOSTNAME_STRICT_HTTPS (+6 more)

### Community 70 - "Prod App Networks"
Cohesion: 0.18
Nodes (10): external, name, name, networks, forum_public_net, services, volumes, alembic_versions (+2 more)

### Community 71 - "Prod App Dependencies"
Cohesion: 0.20
Nodes (11): depends_on, condition, db, redis, condition, taskiq-worker, command, depends_on (+3 more)

### Community 72 - "Prod Keycloak DB"
Cohesion: 0.18
Nodes (11): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, env_file, environment, image, networks, ports (+3 more)

### Community 78 - "Compose Dev Deps"
Cohesion: 0.22
Nodes (10): depends_on, env_file, extra_hosts, ports, condition, db, redis, condition (+2 more)

### Community 80 - "Registration Terms Docs"
Cohesion: 0.25
Nodes (6): find_execution_id(), enable-registration-terms.sh script, themes/forum/login/register.ftl termsAccepted checkbox, Forum backend (FastAPI + UoW + MessageBus CQRS + Taskiq + Alembic), Keycloak FormAction SPI registration-terms-and-conditions, Forum (project overview)

### Community 85 - "Compose Dev Builds"
Cohesion: 0.28
Nodes (9): build, context, dockerfile, taskiq-worker, build, build, command, env_file (+1 more)

### Community 86 - "Compose Dev Volumes"
Cohesion: 0.44
Nodes (9): volumes, volumes, volumes, volumes, volumes, read_only, source, target (+1 more)

### Community 87 - "Prod App Service A"
Cohesion: 0.22
Nodes (9): command, env_file, image, networks, ports, pull_policy, restart, volumes (+1 more)

### Community 88 - "Prod App Service B"
Cohesion: 0.22
Nodes (9): command, env_file, image, networks, ports, pull_policy, restart, volumes (+1 more)

### Community 89 - "Compose Dev Healthchecks"
Cohesion: 0.53
Nodes (9): healthcheck, interval, retries, start_period, test, timeout, healthcheck, healthcheck (+1 more)

### Community 90 - "Compose Dev Resources"
Cohesion: 0.22
Nodes (9): resources, deploy, env_file, image, ports, restart, memory, limits (+1 more)

### Community 91 - "Prod Keycloak Networks"
Cohesion: 0.22
Nodes (8): external, name, name, networks, forum_public_net, services, volumes, keycloak_pg_data

### Community 92 - "Prod Keycloak Postgres"
Cohesion: 0.22
Nodes (9): keycloak-postgres, command, depends_on, image, networks, ports, condition, restart (+1 more)

### Community 95 - "Prod Taskiq Services"
Cohesion: 0.25
Nodes (8): taskiq-worker, taskiq-scheduler, command, depends_on, env_file, networks, restart, condition

### Community 96 - "Prod App Service C"
Cohesion: 0.25
Nodes (8): command, depends_on, image, networks, ports, pull_policy, restart, frontend

### Community 97 - "Prod App Volumes"
Cohesion: 0.57
Nodes (7): volumes, volumes, volumes, volumes, source, target, type

### Community 98 - "Prod DB Environment"
Cohesion: 0.29
Nodes (7): environment, FORUM_DB_DATABASE, FORUM_DB_USER, FORUM_TEST_DB_DATABASE, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER

### Community 99 - "Prod App Healthchecks"
Cohesion: 0.43
Nodes (7): healthcheck, interval, retries, start_period, test, timeout, healthcheck

### Community 103 - "Frontend Shell Docs"
Cohesion: 0.29
Nodes (7): Frontend index.html app shell (header, nav, notify panel, #app, footer), Chats nav link with unread badge (data-chats-badge), Login link /api/auth/start, src/services/forum-api.js (single API adapter replacing mocks), Keycloak OIDC authentication (HttpOnly cookies, refresh), Personal 1-on-1 chats with viewport read marking, Frontend SPA (src/{data,services,ui,styles}, hash routing)

### Community 105 - "Admin Panel Docs"
Cohesion: 0.33
Nodes (6): sqladmin base.html template, sqladmin login.html (Keycloak redirect login), SQLAdmin admin panel (/admin, Keycloak role FORUM_ADMIN_ROLE), nh3 (HTML sanitizer), sqladmin==0.20.1, Backend Python requirements

### Community 106 - "Taskiq & Notifications Docs"
Cohesion: 0.33
Nodes (5): Notification panel and badge (data-notify-*), Taskiq task queue (service_layer/tasks), taskiq==0.11.18 / taskiq-redis, Background task flow (TaskIQ Scheduler -> Worker -> Service Task), Notifications on replies and quotes

### Community 107 - "Admin Delete Consent Flow"
Cohesion: 0.40
Nodes (6): Delete modal confirm-checkbox script (adds confirm=1, AJAX DELETE), sqladmin details.html (object detail view), sqladmin list.html (list view, export, search, pagination, actions), Delete confirmation modal (#modal-delete with delete_warning and consent checkbox), Details custom action confirmation modal, List custom action confirmation modal

### Community 75 - "SQLAdmin Macros"
Cohesion: 0.22
Nodes (10): display_menu macro, menu_category macro, menu_item macro, render_field macro, render_form_fields macro, sqladmin create.html (Add model form), sqladmin edit.html (Edit model form), sqladmin error.html (+2 more)

## Knowledge Gaps
- **14 isolated node(s):** `forum.keycloak:forum-registration-terms`, `Forum Logo (meditating figure, leaf-tree emblem, circular green frame)`, `Login Theme Logo (meditating figure, leaf-tree emblem)`, `Contact Portrait Photo (man in blue blazer, autumn park)`, `Logout Icon (arrow exiting door outline)` (+9 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1089 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **61 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DomainError` connect `Domain Errors & Topic Routers (3)` to `pytest`, `AbstractUnitOfWork`, `Domain Errors & Topic Routers`, `Anti-Spam Guard`, `handlers/categories.py`, `Domain Errors & Topic Routers (2)`, `Topic Title Editing`, `AbstractUnitOfWork (2)`, `test_acl.py`, `routers/users.py`, `User Registration & Deletion`, `.commit`, `.commit (2)`, `assemblers.py (2)`, `Domain Errors & Topic Routers (4)`, `Domain Errors & Topic Routers (5)`, `AbstractUnitOfWork (3)`, `Domain Errors & Topic Routers (6)`, `Support Ticket Schema`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Are the 45 inferred relationships involving `DomainError` (e.g. with `raise_http_from_domain()` and `create_topic()`) actually correct?**
  _`DomainError` has 45 INFERRED edges - model-reasoned connections that need verification._
- **What connects `forum.keycloak:forum-registration-terms`, `Forum Logo (meditating figure, leaf-tree emblem, circular green frame)`, `Login Theme Logo (meditating figure, leaf-tree emblem)` to the rest of the system?**
  _14 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Keycloak Registration Terms SPI` be split into smaller, more focused modules?**
  _Cohesion score 0.07307692307692308 - nodes in this community are weakly interconnected._
- **Why does `AbstractUnitOfWork` connect `Anti-Spam Guard` to `User Registration & Deletion`, `.commit`, `pytest`, `AbstractUnitOfWork`, `Topic Title Editing (2)`, `AbstractUnitOfWork (3)`, `Domain Events`, `handlers/categories.py`, `Notifications Repo & Tests`, `Unit of Work Session`, `assemblers.py (2)`, `AbstractUnitOfWork (2)`, `test_acl.py`, `Guest Visit Tracking (2)`, `Guest Visit Tracking`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `log()` (e.g. with `async_wrapper()` and `sync_wrapper()`) actually correct?**
  _`log()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `API Response Schemas` be split into smaller, more focused modules?**
  _Cohesion score 0.05143638850889193 - nodes in this community are weakly interconnected._