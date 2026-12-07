package com.opencampus.core;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * 验证核心内置的公告服务已经接进 Main：目录可见、可查询、受配置启禁用控制。
 */
class MainBuiltinServiceTest {

    @TempDir
    Path temporaryDirectory;

    @Test
    void listsBuiltinAnnouncementServiceWhenEnabled() throws IOException {
        Path config = config("announcement_query.enabled=true");

        String out = run("--config", config.toString(), "--list");

        assertTrue(out.contains("announcement_query"), out);
        assertTrue(out.contains("公告查询"), out);
    }

    @Test
    void queriesBuiltinAnnouncementServiceThroughCli() throws IOException {
        Path config = config("announcement_query.enabled=true");

        String out = run("--config", config.toString(),
                "--query", "announcement_query", "keyword=图书馆");

        assertTrue(out.contains("图书馆闭馆通知"), out);
        assertTrue(out.contains("服务通知"), out);
    }

    @Test
    void acceptsAnnouncementAliasFromPlan() throws IOException {
        Path config = config("announcement.enabled=true");

        String out = run("--config", config.toString(), "--list");

        assertTrue(out.contains("announcement_query"), out);
    }

    @Test
    void hidesDisabledBuiltinServiceFromCatalog() throws IOException {
        Path config = config("announcement_query.enabled=false");

        String out = run("--config", config.toString(), "--list");

        assertFalse(out.contains("announcement_query"), out);
    }

    @Test
    void reportsServiceDisabledWhenBuiltinServiceIsDisabled() throws IOException {
        Path config = config("announcement_query.enabled=false");

        String out = run("--config", config.toString(),
                "--query", "announcement_query", "keyword=图书馆");

        assertTrue(out.contains("SERVICE_DISABLED"), out);
    }

    private Path config(String enabledLine) throws IOException {
        Path file = temporaryDirectory.resolve("plugins.properties");
        String pluginsDirectory = temporaryDirectory.resolve("plugins")
                .toString()
                .replace('\\', '/');

        Files.writeString(
                file,
                enabledLine + System.lineSeparator()
                        + "plugins.directory=" + pluginsDirectory + System.lineSeparator(),
                StandardCharsets.UTF_8
        );

        return file;
    }

    private static String run(String... args) {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        ByteArrayOutputStream err = new ByteArrayOutputStream();

        try (PrintStream stdout = new PrintStream(out, true, StandardCharsets.UTF_8);
             PrintStream stderr = new PrintStream(err, true, StandardCharsets.UTF_8)) {
            int exitCode = Main.run(args, new ByteArrayInputStream(new byte[0]), stdout, stderr);

            assertEquals(0, exitCode, err.toString(StandardCharsets.UTF_8));
        }

        return out.toString(StandardCharsets.UTF_8);
    }
}
