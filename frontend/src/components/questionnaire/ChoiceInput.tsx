import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Question } from '@/api/questionnaireApi';
import { colors } from '@/theme/colors';

export function ChoiceInput({
  question,
  value,
  onChange,
}: {
  question: Question;
  value: any;
  onChange: (v: any) => void;
}) {
  const multi = question.question_type === 'multi_choice';
  const icons: Record<string, string> = question.config?.icons || {};
  const selected = (v: string) => (multi ? Array.isArray(value) && value.includes(v) : value === v);
  const toggle = (v: string) => {
    if (multi) {
      const a = Array.isArray(value) ? value : [];
      onChange(a.includes(v) ? a.filter((x) => x !== v) : [...a, v]);
    } else {
      onChange(v);
    }
  };
  return (
    <View>
      {question.options.map((o) => {
        const isSel = selected(o.option_value);
        const icon = icons[o.option_value];
        return (
          <TouchableOpacity
            key={o.id}
            style={[s.option, isSel && s.sel]}
            onPress={() => toggle(o.option_value)}
            activeOpacity={0.8}
          >
            {icon ? <Text style={s.icon}>{icon}</Text> : null}
            <Text style={[s.text, isSel && s.textSel]}>{o.option_label}</Text>
            <View style={[s.dot, isSel && s.dotSel]}>{isSel ? <View style={s.dotInner} /> : null}</View>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}

const s = StyleSheet.create({
  option: {
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1.5,
    borderColor: colors.border,
    borderRadius: 12,
    padding: 15,
    marginBottom: 10,
    backgroundColor: colors.white,
  },
  sel: { borderColor: colors.accent, backgroundColor: colors.background },
  icon: { fontSize: 17, marginRight: 12 },
  dot: {
    marginLeft: 'auto',
    width: 18,
    height: 18,
    borderRadius: 9,
    borderWidth: 2,
    borderColor: colors.textMuted,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dotSel: { borderColor: colors.accent },
  dotInner: { width: 9, height: 9, borderRadius: 5, backgroundColor: colors.accent },
  text: { fontSize: 15, color: colors.text, flexShrink: 1 },
  textSel: { fontWeight: '700' },
});
