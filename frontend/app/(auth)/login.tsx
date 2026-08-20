import React, { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { Link, router } from "expo-router";
import { authApi } from "@/api/authApi";
import { getErrorMessage } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { ScreenContainer } from "@/components/ScreenContainer";
import { Input } from "@/components/Input";
import { Button } from "@/components/Button";
import { GoogleButton } from "@/components/GoogleButton";
import { Divider } from "@/components/Divider";
import { colors } from "@/theme/colors";
import { isValidEmail } from "@/utils/validators";

export default function LoginScreen() {
  const { loginWithTokens } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    setError(null);

    if (!isValidEmail(email)) {
      setError("Enter a valid email address.");
      return;
    }
    if (!password) {
      setError("Enter your password.");
      return;
    }

    setLoading(true);
    try {
      const { data } = await authApi.login(email.trim().toLowerCase(), password);

      if (data.totp_required && data.email) {
        router.push({
          pathname: "/(auth)/verify-totp",
          params: { email: data.email },
        });
        return;
      }

      if (data.otp_required) {
        router.push({
          pathname: "/(auth)/verify-otp",
          params: { email: email.trim().toLowerCase(), purpose: "LOGIN_2FA" },
        });
        return;
      }

      if (data.access_token && data.refresh_token) {
        await loginWithTokens(data.access_token, data.refresh_token);
        router.replace("/(app)/questionnaire");
      }
    } catch (err) {
      const message = getErrorMessage(err);
      if (message.toLowerCase().includes("verify your email")) {
        router.push({
          pathname: "/(auth)/verify-otp",
          params: { email: email.trim().toLowerCase(), purpose: "EMAIL_VERIFICATION" },
        });
        return;
      }
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScreenContainer title="Welcome back" subtitle="Log in to your Student Portal account.">
      <Input
        label="Email"
        placeholder="you@example.com"
        keyboardType="email-address"
        value={email}
        onChangeText={setEmail}
      />
      <Input
        label="Password"
        placeholder="••••••••"
        secureTextEntry
        value={password}
        onChangeText={setPassword}
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <Button title="Login" onPress={handleLogin} loading={loading} />

      <Divider />

      <GoogleButton onError={setError} disabled={loading} />

      <View style={styles.row}>
        <Link href="/(auth)/forgot-password" asChild>
          <TouchableOpacity>
            <Text style={styles.link}>Forgot Password?</Text>
          </TouchableOpacity>
        </Link>
      </View>

      <View style={styles.footerRow}>
        <Text style={styles.footerText}>Don't have an account? </Text>
        <Link href="/(auth)/register" asChild>
          <TouchableOpacity>
            <Text style={styles.link}>Register</Text>
          </TouchableOpacity>
        </Link>
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  error: { color: colors.danger, fontSize: 13, marginBottom: 12 },
  row: { marginTop: 16, alignItems: "center" },
  footerRow: { marginTop: 20, flexDirection: "row", justifyContent: "center" },
  footerText: { color: colors.textMuted, fontSize: 14 },
  link: { color: colors.primary, fontSize: 14, fontWeight: "700" },
});
