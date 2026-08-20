import React, { useEffect, useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { authApi, OtpPurpose } from "@/api/authApi";
import { getErrorMessage } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { ScreenContainer } from "@/components/ScreenContainer";
import { Input } from "@/components/Input";
import { Button } from "@/components/Button";
import { colors } from "@/theme/colors";
import { isSixDigitOtp } from "@/utils/validators";

const SUBTITLES: Record<OtpPurpose, string> = {
  EMAIL_VERIFICATION: "Enter the 6-digit code we emailed you to verify your account.",
  LOGIN_2FA: "Enter the 6-digit code we emailed you to finish logging in.",
  PASSWORD_RESET: "Enter the 6-digit code we emailed you to reset your password.",
};

const RESEND_COOLDOWN_SECONDS = 60;

export default function VerifyOtpScreen() {
  const { loginWithTokens } = useAuth();
  const params = useLocalSearchParams<{ email: string; purpose: OtpPurpose }>();
  const email = params.email ?? "";
  const purpose = (params.purpose as OtpPurpose) || "EMAIL_VERIFICATION";

  const [otp, setOtp] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [resendLoading, setResendLoading] = useState(false);
  const [cooldown, setCooldown] = useState(0);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(timer);
  }, [cooldown]);

  const handleVerify = async () => {
    setError(null);
    setInfo(null);

    if (!isSixDigitOtp(otp)) {
      setError("Enter the 6-digit code.");
      return;
    }

    setLoading(true);
    try {
      if (purpose === "EMAIL_VERIFICATION") {
        await authApi.verifyEmail(email, otp);
        router.replace("/(auth)/login");
        return;
      }

      if (purpose === "LOGIN_2FA") {
        const { data } = await authApi.verifyLoginOtp(email, otp);
        if (data.access_token && data.refresh_token) {
          await loginWithTokens(data.access_token, data.refresh_token);
          router.replace("/(app)/questionnaire");
        }
        return;
      }

      if (purpose === "PASSWORD_RESET") {
        const { data } = await authApi.verifyResetOtp(email, otp);
        router.replace({
          pathname: "/(auth)/reset-password",
          params: { resetToken: data.reset_token },
        });
        return;
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    setError(null);
    setInfo(null);
    setResendLoading(true);
    try {
      await authApi.resendOtp(email, purpose);
      setInfo("A new code has been sent.");
      setCooldown(RESEND_COOLDOWN_SECONDS);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setResendLoading(false);
    }
  };

  return (
    <ScreenContainer title="Verify your code" subtitle={SUBTITLES[purpose]}>
      <Input
        label="6-digit code"
        placeholder="123456"
        keyboardType="number-pad"
        maxLength={6}
        value={otp}
        onChangeText={setOtp}
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}
      {info ? <Text style={styles.info}>{info}</Text> : null}

      <Button title="Verify OTP" onPress={handleVerify} loading={loading} />

      <View style={styles.row}>
        <TouchableOpacity onPress={handleResend} disabled={resendLoading || cooldown > 0}>
          <Text style={[styles.link, (resendLoading || cooldown > 0) && styles.linkDisabled]}>
            {cooldown > 0 ? `Resend OTP (${cooldown}s)` : "Resend OTP"}
          </Text>
        </TouchableOpacity>
      </View>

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
  info: { color: colors.success, fontSize: 13, marginBottom: 12 },
  row: { marginTop: 16, alignItems: "center" },
  link: { color: colors.primary, fontSize: 14, fontWeight: "700" },
  linkDisabled: { color: colors.textMuted },
});
