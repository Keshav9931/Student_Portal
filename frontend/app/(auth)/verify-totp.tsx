import React, { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { authApi } from "@/api/authApi";
import { getErrorMessage } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { ScreenContainer } from "@/components/ScreenContainer";
import { Input } from "@/components/Input";
import { Button } from "@/components/Button";
import { colors } from "@/theme/colors";
import { isSixDigitOtp } from "@/utils/validators";

/**
 * Second step of login when the account has authenticator-app (TOTP) 2FA
 * enabled. Distinct from verify-otp.tsx (email-code 2FA) -- there is no
 * "resend" here since the code comes from the user's authenticator app,
 * not something we send.
 */
export default function VerifyTotpScreen() {
  const { loginWithTokens } = useAuth();
  const params = useLocalSearchParams<{ email: string }>();
  const email = params.email ?? "";

  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleVerify = async () => {
    setError(null);

    if (!isSixDigitOtp(code)) {
      setError("Enter the 6-digit code from your authenticator app.");
      return;
    }

    setLoading(true);
    try {
      const { data } = await authApi.verifyLoginTotp(email, code);
      if (data.access_token && data.refresh_token) {
        await loginWithTokens(data.access_token, data.refresh_token);
        router.replace("/(app)/questionnaire");
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScreenContainer
      title="Two-factor authentication"
      subtitle="Enter the 6-digit code from your authenticator app."
    >
      <Input
        label="Authenticator code"
        placeholder="123456"
        keyboardType="number-pad"
        maxLength={6}
        value={code}
        onChangeText={setCode}
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <Button title="Verify" onPress={handleVerify} loading={loading} />

      <View style={styles.row}>
        <TouchableOpacity onPress={() => router.replace("/(auth)/login")}>
          <Text style={styles.link}>Back to Login</Text>
        </TouchableOpacity>
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  error: { color: colors.danger, fontSize: 13, marginBottom: 12 },
  row: { marginTop: 16, alignItems: "center" },
  link: { color: colors.primary, fontSize: 14, fontWeight: "700" },
});
