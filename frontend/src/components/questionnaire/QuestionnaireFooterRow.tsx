import React from 'react';
import { ActivityIndicator, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { colors } from '@/theme/colors';

export function QuestionnaireFooterRow({
  onNext,
  onSkip,
  showSkip,
  loading,
  nextLabel,
}: {
  onNext: () => void;
  onSkip?: () => void;
  showSkip: boolean;
  loading?: boolean;
  nextLabel: string;
}) {
  return (
    <View style={s.row}>
      {showSkip ? (
        <TouchableOpacity onPress={onSkip} disabled={loading} style={s.skip}>
          <Text style={s.skipText}>‹ Skip for now</Text>
        </TouchableOpacity>
      ) : (
        <View />
      )}
      <TouchableOpacity style={[s.btn, loading && s.disabled]} onPress={onNext} disabled={loading}>
        {loading ? (
          <ActivityIndicator color={colors.white} />
        ) : (
          <Text style={s.btnText}>{nextLabel} →</Text>
        )}
      </TouchableOpacity>
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 24 },
  skip: { paddingVertical: 10, paddingRight: 10 },
  skipText: { color: colors.textMuted, fontSize: 14, fontWeight: '600' },
  btn: {
    height: 52,
    minWidth: 120,
    paddingHorizontal: 22,
    borderRadius: 12,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  disabled: { opacity: 0.6 },
  btnText: { color: colors.white, fontSize: 15, fontWeight: '800' },
});
