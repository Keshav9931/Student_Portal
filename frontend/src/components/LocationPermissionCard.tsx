import React from "react";
import { Linking, Platform, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { colors } from "@/theme/colors";
import { useLocationPermission } from "@/hooks/useLocationPermission";

export function LocationPermissionCard() {
  const { status, requestPermission } = useLocationPermission();

  if (status === "checking") return null;

  const handlePress = async () => {
    if (status === "denied") {
      // Once denied, the OS won't show the prompt again -- send the user
      // to Settings instead of silently doing nothing.
      Linking.openSettings();
      return;
    }
    await requestPermission();
  };

  return (
    <View style={styles.card}>
      <View style={styles.textBlock}>
        <Text style={styles.title}>Location access</Text>
        <Text style={styles.subtitle}>
          {status === "granted"
            ? "Enabled — we can show campus resources near you."
            : "Allow location access so we can show campus resources near you."}
        </Text>
      </View>

      {status === "granted" ? (
        <View style={styles.badge}>
          <Text style={styles.badgeText}>Enabled</Text>
        </View>
      ) : (
        <TouchableOpacity style={styles.button} onPress={handlePress}>
          <Text style={styles.buttonText}>{status === "denied" ? "Open Settings" : "Enable"}</Text>
        </TouchableOpacity>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    backgroundColor: colors.background,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 14,
    marginBottom: 20,
  },
  textBlock: { flex: 1, marginRight: 12 },
  title: { fontSize: 14, fontWeight: "700", color: colors.text, marginBottom: 2 },
  subtitle: { fontSize: 12, color: colors.textMuted, lineHeight: 16 },
  button: { backgroundColor: colors.primary, paddingVertical: 8, paddingHorizontal: 14, borderRadius: 8 },
  buttonText: { color: colors.white, fontSize: 12, fontWeight: "700" },
  badge: { backgroundColor: "#E4F3EB", paddingVertical: 6, paddingHorizontal: 12, borderRadius: 8 },
  badgeText: { color: colors.success, fontSize: 12, fontWeight: "700" },
});
