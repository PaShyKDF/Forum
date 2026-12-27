package forum.keycloak.authentication.forms;

import java.util.Collections;
import java.util.List;
import javax.ws.rs.core.MultivaluedMap;
import org.keycloak.Config;
import org.keycloak.authentication.FormAction;
import org.keycloak.authentication.FormActionFactory;
import org.keycloak.authentication.FormContext;
import org.keycloak.authentication.ValidationContext;
import org.keycloak.events.Errors;
import org.keycloak.forms.login.LoginFormsProvider;
import org.keycloak.models.AuthenticationExecutionModel;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakSessionFactory;
import org.keycloak.models.RealmModel;
import org.keycloak.models.UserModel;
import org.keycloak.models.utils.FormMessage;
import org.keycloak.provider.ConfiguredProvider;
import org.keycloak.provider.ProviderConfigProperty;


/**
 * FormAction: логин на регистрации — только допустимые символы,
 * без служебных и обидных слов.
 *
 * Пустой и занятый логин отклоняет сам Keycloak.
 */
public class RegistrationUsernameRules
        implements FormAction, FormActionFactory, ConfiguredProvider {

    public static final String PROVIDER_ID =
            "registration-username-rules";

    // Keycloak принимает логин и под вторым именем поля
    private static final List<String> FIELDS = List.of(
            UserModel.USERNAME,
            "user.attributes." + UserModel.USERNAME
    );

    private static final AuthenticationExecutionModel.Requirement[]
            REQUIREMENT_CHOICES = {
                AuthenticationExecutionModel.Requirement.REQUIRED,
                AuthenticationExecutionModel.Requirement.DISABLED,
            };

    @Override
    public String getDisplayType() {
        return "Username rules";
    }

    @Override
    public String getReferenceCategory() {
        return "username-rules";
    }

    @Override
    public boolean isConfigurable() {
        return false;
    }

    @Override
    public AuthenticationExecutionModel.Requirement[]
            getRequirementChoices() {
        return REQUIREMENT_CHOICES;
    }

    @Override
    public boolean isUserSetupAllowed() {
        return false;
    }

    @Override
    public void buildPage(
            FormContext context,
            LoginFormsProvider form
    ) {
        // no-op
    }

    @Override
    public void validate(ValidationContext context) {
        MultivaluedMap<String, String> formData =
                context.getHttpRequest().getDecodedFormParameters();
        for (String field : FIELDS) {
            for (String username
                    : formData.getOrDefault(field, List.of())) {
                String error = findError(username);
                if (error != null) {
                    context.error(Errors.INVALID_REGISTRATION);
                    context.validationError(
                            formData,
                            Collections.singletonList(
                                    new FormMessage(
                                            UserModel.USERNAME,
                                            error
                                    )
                            )
                    );
                    return;
                }
            }
        }
        context.success();
    }

    private static String findError(String username) {
        if (username.isBlank()) {
            return null;
        }
        if (!UsernameRules.hasValidFormat(username)) {
            return "usernameFormat";
        }
        return UsernameRules.isForbidden(username)
                ? "usernameForbidden"
                : null;
    }

    @Override
    public void success(FormContext context) {
        // no-op
    }

    @Override
    public boolean requiresUser() {
        return false;
    }

    @Override
    public boolean configuredFor(
            KeycloakSession session,
            RealmModel realm,
            UserModel user
    ) {
        return true;
    }

    @Override
    public void setRequiredActions(
            KeycloakSession session,
            RealmModel realm,
            UserModel user
    ) {
        // no-op
    }

    @Override
    public String getHelpText() {
        return "Rejects reserved, offensive and malformed usernames.";
    }

    @Override
    public List<ProviderConfigProperty> getConfigProperties() {
        return Collections.emptyList();
    }

    @Override
    public FormAction create(KeycloakSession session) {
        return this;
    }

    @Override
    public void init(Config.Scope config) {
        // no-op
    }

    @Override
    public void postInit(KeycloakSessionFactory factory) {
        // no-op
    }

    @Override
    public void close() {
        // no-op
    }

    @Override
    public String getId() {
        return PROVIDER_ID;
    }
}
