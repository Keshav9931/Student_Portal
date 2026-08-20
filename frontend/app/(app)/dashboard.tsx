import React, { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { router } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/Button";
import { LocationPermissionCard } from "@/components/LocationPermissionCard";
import { colors } from "@/theme/colors";

export default function DashboardScreen() {
  const { user, logout } = useAuth();
  const [loggingOut, setLoggingOut] = useState(false);

  const handleLogout = async () => {
    setLoggingOut(true);
    await logout();
    router.replace("/(auth)/login");
  };

  return (
    <SafeAreaView style={styles.safe}>
      <View style={styles.card}>
        <Text style={styles.title}>Welcome{user ? `, ${user.full_name}` : ""} 👋</Text>
        <Text style={styles.subtitle}>You're signed in to the Student Portal.</Text>

        {user ? (
          <View style={styles.infoBlock}>
            <Row label="Email" value={user.email} />
            <Row label="Verified" value={user.is_verified ? "Yes" : "No"} />
            <Row label="Roles" value={user.roles} />
            <Row label="2FA" value={user.totp_enabled ? "Enabled" : "Disabled"} />
          </View>
        ) : null}

        <LocationPermissionCard />

        <TouchableOpacity style={styles.securityLink} onPress={() => router.push("/(app)/security")}>
          <Text style={styles.securityLinkText}>Manage two-factor authentication</Text>
        </TouchableOpacity>

        <Button title="Logout" variant="secondary" onPress={handleLogout} loading={loggingOut} />
      </View>
    </SafeAreaView>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={styles.rowValue}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background, padding: 20, justifyContent: "center" },
  card: {
    width: "100%",
    maxWidth: 420,
    alignSelf: "center",
    backgroundColor: colors.surface,
    borderRadius: 16,
    padding: 24,
  },
  title: { fontSize: 22, fontWeight: "800", color: colors.text, marginBottom: 6 },
  subtitle: { fontSize: 14, color: colors.textMuted, marginBottom: 20 },
  infoBlock: { marginBottom: 24, borderTopWidth: 1, borderTopColor: colors.border, paddingTop: 16 },
  row: { flexDirection: "row", justifyContent: "space-between", marginBottom: 10 },
  rowLabel: { color: colors.textMuted, fontSize: 13 },
  rowValue: { color: colors.text, fontSize: 13, fontWeight: "600" },
  securityLink: { alignItems: "center", marginBottom: 16 },
  securityLinkText: { color: colors.primary, fontSize: 14, fontWeight: "700" },
});
