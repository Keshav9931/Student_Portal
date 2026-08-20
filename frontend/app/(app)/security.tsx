import React, { useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { router } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { authApi } from "@/api/authApi";
import { getErrorMessage } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/Button";
import { Input } from "@/components/Input";
import { colors } from "@/theme/colors";
import { isSixDigitOtp } from "@/utils/validators";

/**
 * Lets the signed-in user turn authenticator-app (TOTP) 2FA on or off.
 *
 * Setup is two steps, matching the backend: /2fa/totp/setup returns a new
 * secret (shown once, never persisted client-side beyond this screen's
 * state), then the user must submit one valid code from their
 * authenticator app to /2fa/totp/enable before it actually turns on.
 */
export default function SecurityScreen() {
  const { user, refreshCurrentUser } = useAuth();

  const [pendingSecret, setPendingSecret] = useState<string | null>(null);
  const [pendingUri, setPendingUri] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const totpEnabled = !!user?.totp_enabled;

  const handleStartSetup = async () => {
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const { data } = await authApi.totpSetup();
      setPendingSecret(data.secret);
      setPendingUri(data.otpauth_url);
      setCode("");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleEnable = async () => {
    setError(null);
    setInfo(null);

    if (!isSixDigitOtp(code)) {
      setError("Enter the 6-digit code from your authenticator app.");
      return;
    }

    setLoading(true);
    try {
      await authApi.totpEnable(code);
      setPendingSecret(null);
      setPendingUri(null);
      setCode("");
      setInfo("Two-factor authentication is now enabled.");
      await refreshCurrentUser();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleDisable = async () => {
    setError(null);
    setInfo(null);

    if (!isSixDigitOtp(code)) {
      setError("Enter the 6-digit code from your authenticator app to confirm.");
      return;
    }

    setLoading(true);
    try {
      await authApi.totpDisable(code);
      setCode("");
      setInfo("Two-factor authentication has been disabled.");
      await refreshCurrentUser();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.card}>
          <Text style={styles.title}>Two-factor authentication</Text>
          <Text style={styles.subtitle}>
            Add an authenticator app (Google Authenticator, Authy, 1Password, etc.) as a second step when
            logging in.
          </Text>

          <View style={styles.statusRow}>
            <Text style={styles.statusLabel}>Status</Text>
            <View style={totpEnabled ? styles.badgeOn : styles.badgeOff}>
              <Text style={totpEnabled ? styles.badgeOnText : styles.badgeOffText}>
                {totpEnabled ? "Enabled" : "Disabled"}
              </Text>
            </View>
          </View>

          {error ? <Text style={styles.error}>{error}</Text> : null}
          {info ? <Text style={styles.info}>{info}</Text> : null}

          {!totpEnabled && !pendingSecret ? (
            <Button title="Set up 2FA" onPress={handleStartSetup} loading={loading} />
          ) : null}

          {!totpEnabled && pendingSecret ? (
            <View style={styles.setupBlock}>
              <Text style={styles.stepLabel}>1. Add this key to your authenticator app</Text>
              <Text selectable style={styles.secretText}>
                {pendingSecret}
              </Text>
              <Text selectable style={styles.uriText}>
                {pendingUri}
              </Text>

              <Text style={styles.stepLabel}>2. Enter the 6-digit code it shows</Text>
              <Input
                label="Authenticator code"
                placeholder="123456"
                keyboardType="number-pad"
                maxLength={6}
                value={code}
                onChangeText={setCode}
              />
              <Button title="Enable 2FA" onPress={handleEnable} loading={loading} />
            </View>
          ) : null}

          {totpEnabled ? (
            <View style={styles.setupBlock}>
              <Text style={styles.stepLabel}>Enter a current code to disable 2FA</Text>
              <Input
                label="Authenticator code"
                placeholder="123456"
                keyboardType="number-pad"
                maxLength={6}
                value={code}
                onChangeText={setCode}
              />
              <Button title="Disable 2FA" variant="secondary" onPress={handleDisable} loading={loading} />
            </View>
          ) : null}

          <View style={styles.backRow}>
            <Button title="Back to Dashboard" variant="secondary" onPress={() => router.back()} />
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  scroll: { flexGrow: 1, justifyContent: "center", padding: 20 },
  card: {
    width: "100%",
    maxWidth: 420,
    alignSelf: "center",
    backgroundColor: colors.surface,
    borderRadius: 16,
    padding: 24,
  },
  title: { fontSize: 22, fontWeight: "800", color: colors.text, marginBottom: 6 },
  subtitle: { fontSize: 14, color: colors.textMuted, marginBottom: 20, lineHeight: 20 },
  statusRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    borderTopWidth: 1,
    borderBottomWidth: 1,
    borderColor: colors.border,
    paddingVertical: 14,
    marginBottom: 20,
  },
  statusLabel: { fontSize: 14, fontWeight: "600", color: colors.text },
  badgeOn: { backgroundColor: "#E4F3EB", paddingVertical: 6, paddingHorizontal: 12, borderRadius: 8 },
  badgeOnText: { color: colors.success, fontSize: 12, fontWeight: "700" },
  badgeOff: { backgroundColor: colors.background, paddingVertical: 6, paddingHorizontal: 12, borderRadius: 8 },
  badgeOffText: { color: colors.textMuted, fontSize: 12, fontWeight: "700" },
  error: { color: colors.danger, fontSize: 13, marginBottom: 12 },
  info: { color: colors.success, fontSize: 13, marginBottom: 12 },
  setupBlock: { marginTop: 8 },
  stepLabel: { fontSize: 13, fontWeight: "700", color: colors.text, marginBottom: 8, marginTop: 8 },
  secretText: {
    fontSize: 16,
    fontWeight: "700",
    color: colors.text,
    letterSpacing: 2,
    backgroundColor: colors.background,
    borderRadius: 8,
    padding: 12,
    marginBottom: 8,
  },
  uriText: {
    fontSize: 11,
    color: colors.textMuted,
    marginBottom: 16,
  },
  backRow: { marginTop: 20 },
});
