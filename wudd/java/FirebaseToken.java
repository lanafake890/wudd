package org.kivy.android;

import android.util.Log;
import com.google.firebase.messaging.FirebaseMessaging;

public class FirebaseToken {
    public static void getToken() {
        FirebaseMessaging.getInstance().getToken()
            .addOnCompleteListener(task -> {
                if (!task.isSuccessful()) {
                    Log.w("FCM", "Fetching FCM registration token failed", task.getException());
                    return;
                }

                String token = task.getResult();
                Log.d("FCM_TOKEN", token);
            });
    }
}
