import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { colors } from '@/theme/colors';

export function QuestionnaireProgressHeader({
  current,
  total,
  label = 'QUICK CALIBRATION',
}: {
  current: number;
  total: number;
  label?: string;
}) {
  const p = total ? Math.min(current / total, 1) : 0;
  return (
    <View style={s.wrap}>
      <View style={s.row}>
        <Text style={s.title}>{label}</Text>
        <Text style={s.count}>
          {Math.min(current, total)} / {total}
        </Text>
      </View>
      <View style={s.track}>
        <View style={[s.fillStart, { width: `${p * 100}%` }]} />
        {p > 0 ? <View style={s.fillEnd} /> : null}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { marginBottom: 24 },
  row: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 10 },
  title: { fontSize: 12, fontWeight: '700', color: colors.textMuted, letterSpacing: 1.5 },
  count: { fontSize: 12, fontWeight: '700', color: colors.onboardLabel },
  track: {
    height: 6,
    borderRadius: 6,
    backgroundColor: colors.onboardTrack,
    overflow: 'hidden',
    flexDirection: 'row',
  },
  fillStart: { height: '100%', backgroundColor: colors.onboardAccentStart, borderRadius: 6 },
  fillEnd: { position: 'absolute', right: 0, width: 10, height: '100%', backgroundColor: colors.onboardAccentEnd },
});
