import React, { useState } from "react";
import { StyleSheet, Text, TouchableOpacity } from "react-native";
import { router } from "expo-router";
import { authApi } from "@/api/authApi";
import { getErrorMessage } from "@/api/client";
import { ScreenContainer } from "@/components/ScreenContainer";
import { Input } from "@/components/Input";
import { Button } from "@/components/Button";
import { colors } from "@/theme/colors";
import { isValidEmail } from "@/utils/validators";

export default function ForgotPasswordScreen() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    setError(null);

    if (!isValidEmail(email)) {
      setError("Enter a valid email address.");
      return;
    }

    setLoading(true);
    try {
      const normalizedEmail = email.trim().toLowerCase();
      await authApi.forgotPassword(normalizedEmail);
      // Response is deliberately generic (doesn't confirm the account
      // exists) -- we move on to OTP entry regardless.
      router.push({
        pathname: "/(auth)/verify-otp",
        params: { email: normalizedEmail, purpose: "PASSWORD_RESET" },
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScreenContainer
      title="Forgot password"
      subtitle="Enter your account email and we'll send you a code to reset your password."
    >
      <Input
        label="Email"
        placeholder="you@example.com"
        keyboardType="email-address"
        value={email}
        onChangeText={setEmail}
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <Button title="Send OTP" onPress={handleSend} loading={loading} />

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
