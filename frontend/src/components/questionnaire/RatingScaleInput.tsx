import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { colors } from '@/theme/colors';

/**
 * Numbered rating grid, used for NPS-style questions (e.g. 0-10 "how
 * likely are you to recommend us"). Wraps automatically on narrow screens.
 * For star ratings, see StarRatingInput instead.
 */
export function RatingScaleInput({
  value,
  onChange,
  min = 1,
  max = 5,
  lowLabel,
  highLabel,
}: {
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
  lowLabel?: string;
  highLabel?: string;
}) {
  const items = Array.from({ length: max - min + 1 }, (_, i) => i + min);
  return (
    <View>
      <View style={s.row}>
        {items.map((n) => (
          <TouchableOpacity
            key={n}
            onPress={() => onChange(n)}
            style={[s.item, value === n && s.sel]}
          >
            <Text style={[s.text, value === n && s.selText]}>{n}</Text>
          </TouchableOpacity>
        ))}
      </View>
      {lowLabel || highLabel ? (
        <View style={s.labels}>
          <Text style={s.labelText}>{lowLabel}</Text>
          <Text style={s.labelText}>{highLabel}</Text>
        </View>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  item: {
    width: 46,
    height: 46,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.white,
  },
  sel: { backgroundColor: colors.primary, borderColor: colors.primary },
  text: { fontWeight: '700', color: colors.text },
  selText: { color: colors.white },
  labels: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 12 },
  labelText: { fontSize: 12, color: colors.textMuted },
});
