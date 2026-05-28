package ai.clipspark.android;

import android.app.DownloadManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

public class FileShareHelper {
    private static final String NOTIFICATION_CHANNEL_ID = "clipspark_render";

    private final Context context;

    public FileShareHelper(Context context) {
        this.context = context;
    }

    public void createNotificationChannel() {
        if (android.os.Build.VERSION.SDK_INT < 26) {
            return;
        }
        NotificationChannel channel = new NotificationChannel(NOTIFICATION_CHANNEL_ID, "ClipSpark 渲染", NotificationManager.IMPORTANCE_DEFAULT);
        channel.setDescription("ClipSpark AI 渲染完成提醒");
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager != null) {
            manager.createNotificationChannel(channel);
        }
    }

    public void showRenderNotification(String title, String message) {
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager == null) {
            return;
        }
        Intent intent = new Intent(context, MainActivity.class);
        PendingIntent pendingIntent = PendingIntent.getActivity(context, 0, intent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        android.app.Notification.Builder builder = android.os.Build.VERSION.SDK_INT >= 26
            ? new android.app.Notification.Builder(context, NOTIFICATION_CHANNEL_ID)
            : new android.app.Notification.Builder(context);
        builder
            .setSmallIcon(android.R.drawable.stat_sys_upload_done)
            .setContentTitle(title)
            .setContentText(message)
            .setContentIntent(pendingIntent)
            .setAutoCancel(true);
        manager.notify((int) (System.currentTimeMillis() % 100000), builder.build());
    }

    public void downloadMedia(String url, String filename, String mimeType) {
        try {
            DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
            request.setTitle(filename);
            request.setDescription("ClipSpark AI");
            request.setMimeType(mimeType);
            request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, filename);
            DownloadManager manager = (DownloadManager) context.getSystemService(Context.DOWNLOAD_SERVICE);
            if (manager == null) {
                throw new IllegalStateException("系统下载服务不可用。");
            }
            manager.enqueue(request);
            Toast.makeText(context, "已加入下载队列。", Toast.LENGTH_SHORT).show();
        } catch (Exception exc) {
            Toast.makeText(context, "下载失败：" + exc.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    public void saveToGallery(String url, String filename, String mimeType) throws Exception {
        if (Build.VERSION.SDK_INT < 29) {
            downloadMedia(url, filename, mimeType);
            return;
        }
        ContentResolver resolver = context.getContentResolver();
        boolean video = mimeType != null && mimeType.startsWith("video/");
        Uri collection = video ? MediaStore.Video.Media.EXTERNAL_CONTENT_URI : MediaStore.Images.Media.EXTERNAL_CONTENT_URI;
        ContentValues values = new ContentValues();
        values.put(MediaStore.MediaColumns.DISPLAY_NAME, filename);
        values.put(MediaStore.MediaColumns.MIME_TYPE, mimeType);
        values.put(MediaStore.MediaColumns.RELATIVE_PATH, (video ? Environment.DIRECTORY_MOVIES : Environment.DIRECTORY_PICTURES) + "/ClipSpark");
        values.put(MediaStore.MediaColumns.IS_PENDING, 1);
        Uri outputUri = resolver.insert(collection, values);
        if (outputUri == null) {
            throw new IllegalStateException("无法创建媒体库文件。");
        }
        try {
            downloadToUri(url, outputUri);
            values.clear();
            values.put(MediaStore.MediaColumns.IS_PENDING, 0);
            resolver.update(outputUri, values, null, null);
            Toast.makeText(context, "已保存到相册 ClipSpark。", Toast.LENGTH_SHORT).show();
        } catch (Exception exc) {
            resolver.delete(outputUri, null, null);
            throw exc;
        }
    }

    public File downloadToShareFile(String url, String filename) throws Exception {
        File dir = context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
        if (dir == null) {
            throw new IllegalStateException("外部文件目录不可用。");
        }
        if (!dir.exists() && !dir.mkdirs()) {
            throw new IllegalStateException("无法创建分享目录。");
        }
        File file = new File(dir, filename).getAbsoluteFile();
        HttpURLConnection connection = (HttpURLConnection) new URL(url).openConnection();
        connection.setConnectTimeout(15000);
        connection.setReadTimeout(180000);
        int code = connection.getResponseCode();
        if (code < 200 || code >= 300) {
            throw new IllegalStateException("下载失败 HTTP " + code);
        }
        try (InputStream input = connection.getInputStream(); OutputStream output = new FileOutputStream(file)) {
            byte[] buffer = new byte[64 * 1024];
            int length;
            while ((length = input.read(buffer)) != -1) {
                output.write(buffer, 0, length);
            }
        }
        return file;
    }

    private void downloadToUri(String url, Uri outputUri) throws Exception {
        HttpURLConnection connection = (HttpURLConnection) new URL(url).openConnection();
        connection.setConnectTimeout(15000);
        connection.setReadTimeout(180000);
        int code = connection.getResponseCode();
        if (code < 200 || code >= 300) {
            throw new IllegalStateException("下载失败 HTTP " + code);
        }
        try (
            InputStream input = connection.getInputStream();
            OutputStream output = context.getContentResolver().openOutputStream(outputUri)
        ) {
            if (output == null) {
                throw new IllegalStateException("无法写入媒体库文件。");
            }
            byte[] buffer = new byte[64 * 1024];
            int length;
            while ((length = input.read(buffer)) != -1) {
                output.write(buffer, 0, length);
            }
        }
    }
}
