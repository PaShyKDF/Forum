package forum.keycloak.authentication.forms;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;
import java.util.stream.Collectors;


/**
 * Какие логины можно выбрать при регистрации.
 *
 * Список слов общий с форумом (forbidden_names.txt), разбор повторяет
 * forbidden_names.py, но без кириллицы: в логине её быть не может.
 */
final class UsernameRules {

    private static final Pattern FORMAT =
            Pattern.compile("[A-Za-z][A-Za-z0-9_-]{2,19}");

    private static final List<Pattern> FORBIDDEN = loadPatterns();

    private UsernameRules() {
    }

    static boolean hasValidFormat(String username) {
        return FORMAT.matcher(username).matches();
    }

    static boolean isForbidden(String username) {
        String text = username.toLowerCase(Locale.ROOT)
                .replaceAll("[_-]+", " ")
                // «a_d_m_i_n» → «admin»
                .replaceAll("\\b(\\w)\\W+(?=\\w\\b)", "$1");
        return matches(leet(text))
                || matches(text)
                || matches(leet(text.replaceAll("\\d+\\b", "")));
    }

    private static boolean matches(String variant) {
        String phrase = variant.replaceAll("\\d", "")
                .trim()
                .replaceAll(" +", " ")
                .replaceAll("(.)\\1{2,}", "$1");
        String joined = phrase.replace(" ", "");
        return FORBIDDEN.stream().anyMatch(
                pattern -> pattern.matcher(phrase).find()
                        || pattern.matcher(joined).matches()
        );
    }

    private static String leet(String text) {
        return text.replace('0', 'o')
                .replace('1', 'i')
                .replace('3', 'e')
                .replace('4', 'a')
                .replace('5', 's')
                .replace('7', 't');
    }

    private static List<Pattern> loadPatterns() {
        try (BufferedReader reader = new BufferedReader(
                new InputStreamReader(
                        UsernameRules.class.getResourceAsStream(
                                "/forbidden_names.txt"
                        ),
                        StandardCharsets.UTF_8
                )
        )) {
            return reader.lines()
                    .filter(line -> !line.isEmpty()
                            && !line.startsWith("#"))
                    .map(Pattern::compile)
                    .collect(Collectors.toList());
        } catch (IOException exception) {
            throw new UncheckedIOException(exception);
        }
    }
}
