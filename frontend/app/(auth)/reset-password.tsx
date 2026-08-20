import React, { useState } from "react";
import { StyleSheet, Text, TouchableOpacity } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { authApi } from "@/api/authApi";
import { getErrorMessage } from "@/api/client";
import { ScreenContainer } from "@/components/ScreenContainer";
import { Input } from "@/components/Input";
import { Button } from "@/components/Button";
import { colors } from "@/theme/colors";
import { isStrongPassword, PASSWORD_HINT } from "@/utils/validators";

export default function ResetPasswordScreen() {
  const { resetToken } = useLocalSearchParams<{ resetToken: string }>();
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleReset = async () => {
    setError(null);

    if (!resetToken) {
      setError("Missing reset token. Please restart the forgot-password flow.");
      return;
    }
    if (!isStrongPassword(newPassword)) {
      setError(PASSWORD_HINT);
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);
    try {
      await authApi.resetPassword(resetToken, newPassword, confirmPassword);
      router.replace("/(auth)/login");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScreenContainer title="Reset password" subtitle="Choose a new password for your account.">
      <Input
        label="New password"
        placeholder="••••••••"
        secureTextEntry
        value={newPassword}
        onChangeText={setNewPassword}
      />
      <Input
        label="Confirm new password"
        placeholder="••••••••"
        secureTextEntry
        value={confirmPassword}
        onChangeText={setConfirmPassword}
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <Button title="Reset Password" onPress={handleReset} loading={loading} />

      <TouchableOpacity style={styles.row} onPress={() => router.replace("/(auth)/login")}>
        <Text style={styles.link}>Back to Login</Text>
      </TouchableOpacity>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  error: { color: colors.danger, fontSize: 13, marginBottom: 12 },
  row: { marginTop: 16, alignItems: "center" },
  link: { color: colors.primary, fontSize: 14, fontWeight: "700" },
});
