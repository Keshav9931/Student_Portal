import React from "react";
import { ActivityIndicator, StyleSheet, Text, TouchableOpacity, TouchableOpacityProps } from "react-native";
import { colors } from "@/theme/colors";

interface Props extends TouchableOpacityProps {
  title: string;
  loading?: boolean;
  variant?: "primary" | "secondary";
}

export function Button({ title, loading, variant = "primary", style, disabled, ...rest }: Props) {
  const isSecondary = variant === "secondary";
  return (
    <TouchableOpacity
      style={[
        styles.base,
        isSecondary ? styles.secondary : styles.primary,
        (disabled || loading) ? styles.disabled : null,
        style,
      ]}
      disabled={disabled || loading}
      activeOpacity={0.8}
      {...rest}
    >
      {loading ? (
        <ActivityIndicator color={isSecondary ? colors.primary : colors.white} />
      ) : (
        <Text style={isSecondary ? styles.secondaryText : styles.primaryText}>{title}</Text>
      )}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  base: {
    width: "100%",
    paddingVertical: 14,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    marginTop: 4,
  },
  primary: { backgroundColor: colors.primary },
  secondary: { backgroundColor: "transparent", borderWidth: 1, borderColor: colors.border },
  disabled: { opacity: 0.6 },
  primaryText: { color: colors.white, fontSize: 15, fontWeight: "700" },
  secondaryText: { color: colors.primary, fontSize: 15, fontWeight: "700" },
});
