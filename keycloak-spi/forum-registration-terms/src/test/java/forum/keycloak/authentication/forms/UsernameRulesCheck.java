package forum.keycloak.authentication.forms;

import java.nio.file.Files;
import java.nio.file.Path;


/** Прогоняет общие с форумом примеры (запуск: scripts/build.sh). */
public final class UsernameRulesCheck {

    public static void main(String[] args) throws Exception {
        int count = 0;
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            if (line.isEmpty() || line.startsWith("#")) {
                continue;
            }
            String login = line.substring(2);
            boolean allowed = line.charAt(0) == '+';
            check(UsernameRules.isForbidden(login) != allowed, login);
            check(
                    !allowed || UsernameRules.hasValidFormat(login),
                    login
            );
            count++;
        }
        for (String login : new String[] {
            "ab", "a@b.ru", "1ivan", "\u0430dmin", "ivan petrov",
            "ivan\n", "abcdefghijklmnopqrstu",
        }) {
            check(!UsernameRules.hasValidFormat(login), login);
        }
        check(count > 0, "нет примеров");
        System.out.println("username rules check passed: " + count);
    }

    private static void check(boolean ok, String login) {
        if (!ok) {
            throw new AssertionError(login);
        }
    }
}
