package ai.clipspark.android;

import android.content.Context;
import android.net.Uri;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

public class ApiClient {
    public interface BaseUrlProvider {
        String apiBase();
    }

    private final Context context;
    private final BaseUrlProvider baseUrlProvider;

    public ApiClient(Context context, BaseUrlProvider baseUrlProvider) {
        this.context = context;
        this.baseUrlProvider = baseUrlProvider;
    }

    public String get(String path) throws Exception {
        return readResponse(open(path, "GET", "application/json"));
    }

    public String post(String path, JSONObject body) throws Exception {
        HttpURLConnection connection = open(path, "POST", "application/json");
        writeJson(connection, body);
        return readResponse(connection);
    }

    public String patch(String path, JSONObject body) throws Exception {
        HttpURLConnection connection = open(path, "PATCH", "application/json");
        writeJson(connection, body);
        return readResponse(connection);
    }

    public String uploadVideo(String projectId, Uri uri, String filename) throws Exception {
        String boundary = "ClipSpark-" + UUID.randomUUID();
        HttpURLConnection connection = open("/projects/" + projectId + "/assets", "POST", "multipart/form-data; boundary=" + boundary);
        try (OutputStream output = connection.getOutputStream(); InputStream input = context.getContentResolver().openInputStream(uri)) {
            write(output, "--" + boundary + "\r\n");
            write(output, "Content-Disposition: form-data; name=\"file\"; filename=\"" + filename.replace("\"", "") + "\"\r\n");
            write(output, "Content-Type: video/mp4\r\n\r\n");
            if (input == null) {
                throw new IllegalStateException("无法读取视频文件。");
            }
            byte[] buffer = new byte[64 * 1024];
            int length;
            while ((length = input.read(buffer)) != -1) {
                output.write(buffer, 0, length);
            }
            write(output, "\r\n--" + boundary + "--\r\n");
        }
        return readResponse(connection);
    }

    private void writeJson(HttpURLConnection connection, JSONObject body) throws Exception {
        byte[] bytes = body.toString().getBytes(StandardCharsets.UTF_8);
        connection.setFixedLengthStreamingMode(bytes.length);
        try (OutputStream outputStream = connection.getOutputStream()) {
            outputStream.write(bytes);
        }
    }

    private HttpURLConnection open(String path, String method, String contentType) throws Exception {
        URL url = new URL(baseUrlProvider.apiBase() + path);
        HttpURLConnection connection = (HttpURLConnection) url.openConnection();
        connection.setRequestMethod(method);
        connection.setConnectTimeout(15000);
        connection.setReadTimeout(180000);
        connection.setDoInput(true);
        connection.setDoOutput(!"GET".equals(method));
        connection.setRequestProperty("Content-Type", contentType);
        return connection;
    }

    private String readResponse(HttpURLConnection connection) throws Exception {
        int code = connection.getResponseCode();
        InputStream stream = code >= 200 && code < 300 ? connection.getInputStream() : connection.getErrorStream();
        String text = readAll(stream);
        if (code < 200 || code >= 300) {
            throw new IllegalStateException(text.isEmpty() ? "HTTP " + code : text);
        }
        return text;
    }

    private static void write(OutputStream output, String value) throws Exception {
        output.write(value.getBytes(StandardCharsets.UTF_8));
    }

    private static String readAll(InputStream stream) throws Exception {
        if (stream == null) {
            return "";
        }
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int length;
        while ((length = stream.read(buffer)) != -1) {
            output.write(buffer, 0, length);
        }
        return output.toString("UTF-8");
    }
}
