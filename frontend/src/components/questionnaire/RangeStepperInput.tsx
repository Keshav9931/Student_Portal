import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Question } from '@/api/questionnaireApi';
import { colors } from '@/theme/colors';

export function RangeStepperInput({
  question,
  value,
  onChange,
}: {
  question: Question;
  value: number;
  onChange: (v: number) => void;
}) {
  const min = Number(question.config.min ?? 0);
  const max = Number(question.config.max ?? 10000);
  const step = Number(question.config.step ?? 500);
  const prefix = question.config.prefix ?? '';
  const current = Number(value || min);
  const pct = max > min ? Math.min(1, Math.max(0, (current - min) / (max - min))) : 0;

  return (
    <View style={s.wrap}>
      <Text style={s.value}>
        {prefix}
        {current.toLocaleString('en-IN')}
      </Text>
      <View style={s.track}>
        <View style={[s.fill, { width: `${pct * 100}%` }]} />
        <View style={[s.thumb, { left: `${pct * 100}%` }]} />
      </View>
      <View style={s.row}>
        <TouchableOpacity style={s.btn} onPress={() => onChange(Math.max(min, current - step))}>
          <Text style={s.btnText}>−</Text>
        </TouchableOpacity>
        <TouchableOpacity style={s.btn} onPress={() => onChange(Math.min(max, current + step))}>
          <Text style={s.btnText}>+</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { alignItems: 'center', paddingVertical: 20 },
  value: { fontSize: 30, fontWeight: '800', color: colors.text, marginBottom: 22 },
  track: {
    width: '100%',
    height: 6,
    borderRadius: 6,
    backgroundColor: colors.border,
    marginBottom: 26,
    position: 'relative',
    justifyContent: 'center',
  },
  fill: { position: 'absolute', left: 0, top: 0, height: 6, borderRadius: 6, backgroundColor: colors.onboardAccentEnd },
  thumb: {
    position: 'absolute',
    marginLeft: -10,
    width: 20,
    height: 20,
    borderRadius: 10,
    backgroundColor: colors.white,
    borderWidth: 3,
    borderColor: colors.onboardAccentEnd,
  },
  row: { flexDirection: 'row', gap: 16 },
  btn: {
    width: 56,
    height: 48,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.white,
  },
  btnText: { fontSize: 26, color: colors.text },
});
