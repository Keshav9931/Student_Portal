import React from "react";
import { Modal, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { colors } from "@/theme/colors";

const ITEMS = [
  { label: "Your name", hint: "so we can greet you and personalize your account" },
  { label: "Your email address", hint: "used as your Student Portal login" },
  { label: "Your profile photo", hint: "shown on your dashboard" },
];

interface Props {
  visible: boolean;
  onCancel: () => void;
  onContinue: () => void;
}

export function GoogleConsentModal({ visible, onCancel, onContinue }: Props) {
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onCancel}>
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <Text style={styles.title}>Continue with Google</Text>
          <Text style={styles.subtitle}>
            Student Portal will ask Google's permission to share the following with your account:
          </Text>

          {ITEMS.map((item) => (
            <View key={item.label} style={styles.itemRow}>
              <View style={styles.bullet} />
              <View style={styles.itemText}>
                <Text style={styles.itemLabel}>{item.label}</Text>
                <Text style={styles.itemHint}>{item.hint}</Text>
              </View>
            </View>
          ))}

          <Text style={styles.footnote}>
            You'll confirm this on Google's own sign-in screen next. We never see or store your Google password.
          </Text>

          <View style={styles.actions}>
            <TouchableOpacity style={[styles.button, styles.cancelButton]} onPress={onCancel}>
              <Text style={styles.cancelText}>Cancel</Text>
            </TouchableOpacity>
            <TouchableOpacity style={[styles.button, styles.continueButton]} onPress={onContinue}>
              <Text style={styles.continueText}>Continue</Text>
            </TouchableOpacity>
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.45)",
    alignItems: "center",
    justifyContent: "center",
    padding: 20,
  },
  card: {
    width: "100%",
    maxWidth: 400,
    backgroundColor: colors.surface,
    borderRadius: 16,
    padding: 22,
  },
  title: { fontSize: 18, fontWeight: "800", color: colors.text, marginBottom: 6 },
  subtitle: { fontSize: 13, color: colors.textMuted, marginBottom: 16, lineHeight: 18 },
  itemRow: { flexDirection: "row", alignItems: "flex-start", marginBottom: 12 },
  bullet: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: colors.primary,
    marginTop: 6,
    marginRight: 10,
  },
  itemText: { flex: 1 },
  itemLabel: { fontSize: 14, fontWeight: "700", color: colors.text },
  itemHint: { fontSize: 12, color: colors.textMuted, marginTop: 1 },
  footnote: { fontSize: 11, color: colors.textMuted, marginTop: 4, marginBottom: 20, lineHeight: 16 },
  actions: { flexDirection: "row", gap: 10 },
  button: { flex: 1, paddingVertical: 12, borderRadius: 10, alignItems: "center" },
  cancelButton: { backgroundColor: colors.background, borderWidth: 1, borderColor: colors.border },
  cancelText: { color: colors.text, fontWeight: "700", fontSize: 14 },
  continueButton: { backgroundColor: colors.primary },
  continueText: { color: colors.white, fontWeight: "700", fontSize: 14 },
});
