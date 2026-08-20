/**
 * "Continue with Google" button.
 *
 * Flow: expo-auth-session opens Google's hosted sign-in page (in-app
 * browser on native, popup/redirect on web), gets back an ID token, and we
 * hand that token to our own backend (`POST /auth/google`), which verifies
 * it server-side and returns the same token pair `/login` would. From the
 * app's point of view it's just another way to obtain access/refresh
 * tokens -- everything downstream (AuthContext, route guards, API client)
 * is untouched.
 *
 * Requires EXPO_PUBLIC_GOOGLE_*_CLIENT_ID in .env -- see README.md.
 *
 * NOTE: `responseType` is forced to `IdToken` below. The Google provider
 * in expo-auth-session is *supposed* to auto-switch to IdToken on web when
 * no client secret is set, but that auto-detection has been unreliable
 * across versions (see https://github.com/expo/expo/issues/12808) -- on
 * some setups it silently falls back to the authorization-code flow, which
 * never returns an id_token to the browser at all, hence "Google did not
 * return a sign-in token" even though response.type is "success". Setting
 * it explicitly removes that ambiguity.
 */
import React, { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { router } from "expo-router";
import * as WebBrowser from "expo-web-browser";
import * as AuthSession from "expo-auth-session";
import * as Google from "expo-auth-session/providers/google";
import { authApi } from "@/api/authApi";
import { getErrorMessage } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { colors } from "@/theme/colors";
import { GoogleConsentModal } from "@/components/GoogleConsentModal";

// Required once per app so the in-app browser tab closes itself and hands
// control back to the app after Google redirects.
WebBrowser.maybeCompleteAuthSession();

interface Props {
  onError?: (message: string) => void;
  disabled?: boolean;
}

export function GoogleButton({ onError, disabled }: Props) {
  const { loginWithTokens } = useAuth();
  const [submitting, setSubmitting] = useState(false);
  const [consentVisible, setConsentVisible] = useState(false);

  const webClientId = process.env.EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID || undefined;
  const iosClientId = process.env.EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID || undefined;
  const androidClientId = process.env.EXPO_PUBLIC_GOOGLE_ANDROID_CLIENT_ID || undefined;
  const isConfigured = Boolean(webClientId || iosClientId || androidClientId);

  const [request, response, promptAsync] = Google.useAuthRequest({
    webClientId,
    iosClientId,
    androidClientId,
    // Force the implicit id_token flow explicitly -- see note at top of file.
    responseType: AuthSession.ResponseType.IdToken,
    scopes: ["openid", "profile", "email"],
  });

  useEffect(() => {
    if (!response) return;

    // Dev-only visibility: shows you exactly what Google sent back, so if
    // something's still wrong (e.g. redirect_uri_mismatch) you can see it
    // in the console instead of guessing. Safe to delete once this works.
    if (__DEV__) {
      console.log("[GoogleButton] auth response:", JSON.stringify(response, null, 2));
      console.log("[GoogleButton] redirect URI in use:", AuthSession.makeRedirectUri());
    }

    if (response.type !== "success") {
      if (response.type === "error") {
        const desc = response.error?.description || response.error?.message;
        onError?.(desc ? `Google sign-in failed: ${desc}` : "Google sign-in failed. Please try again.");
      }
      return;
    }

    const idToken =
      response.authentication?.idToken ?? (response.params as Record<string, string> | undefined)?.id_token;

    if (!idToken) {
      onError?.("Google did not return a sign-in token. Please try again.");
      return;
    }

    (async () => {
      setSubmitting(true);
      onError?.("");
      try {
        const { data } = await authApi.google(idToken);

        if (data.totp_required && data.email) {
          router.push({
            pathname: "/(auth)/verify-totp",
            params: { email: data.email },
          });
          return;
        }

        if (data.otp_required && data.email) {
          // 2FA is on -- same OTP screen/endpoint the password login flow
          // already uses, just entered from a different starting point.
          router.push({
            pathname: "/(auth)/verify-otp",
            params: { email: data.email, purpose: "LOGIN_2FA" },
          });
          return;
        }

        if (data.access_token && data.refresh_token) {
          await loginWithTokens(data.access_token, data.refresh_token);
          router.replace("/(app)/questionnaire");
        }
      } catch (err) {
        onError?.(getErrorMessage(err));
      } finally {
        setSubmitting(false);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [response]);

  if (!isConfigured) {
    // No client IDs set up yet -- hide the button rather than show one that
    // can never work. See README.md "Google Sign-In setup".
    return null;
  }

  const busy = submitting || !request || disabled;

  return (
    <>
      <TouchableOpacity
        style={[styles.button, busy ? styles.disabled : null]}
        onPress={() => setConsentVisible(true)}
        disabled={busy}
        activeOpacity={0.8}
      >
        {submitting ? (
          <ActivityIndicator color={colors.text} />
        ) : (
          <View style={styles.content}>
            <View style={styles.gBadge}>
              <Text style={styles.gBadgeText}>G</Text>
            </View>
            <Text style={styles.text}>Continue with Google</Text>
          </View>
        )}
      </TouchableOpacity>

      <GoogleConsentModal
        visible={consentVisible}
        onCancel={() => setConsentVisible(false)}
        onContinue={() => {
          setConsentVisible(false);
          promptAsync();
        }}
      />
    </>
  );
}

const styles = StyleSheet.create({
  button: {
    width: "100%",
    paddingVertical: 13,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.white,
    marginTop: 4,
  },
  disabled: { opacity: 0.6 },
  content: { flexDirection: "row", alignItems: "center", justifyContent: "center" },
  gBadge: {
    width: 20,
    height: 20,
    borderRadius: 10,
    backgroundColor: colors.background,
    alignItems: "center",
    justifyContent: "center",
    marginRight: 10,
  },
  gBadgeText: { fontSize: 12, fontWeight: "800", color: colors.primary },
  text: { color: colors.text, fontSize: 15, fontWeight: "700" },
});
