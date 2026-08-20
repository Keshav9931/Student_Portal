import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { colors } from '@/theme/colors';

export function StarRatingInput({
  value,
  onChange,
  min = 1,
  max = 5,
}: {
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
}) {
  const stars = Array.from({ length: max - min + 1 }, (_, i) => i + min);
  return (
    <View style={s.row}>
      {stars.map((n) => {
        const filled = Number(value) >= n;
        return (
          <TouchableOpacity key={n} style={[s.item, filled && s.itemFilled]} onPress={() => onChange(n)}>
            <Text style={[s.star, filled && s.starFilled]}>{filled ? '★' : '☆'}</Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: 'row', justifyContent: 'space-between' },
  item: {
    width: 50,
    height: 50,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.white,
  },
  itemFilled: { borderColor: colors.accent, backgroundColor: colors.background },
  star: { fontSize: 22, color: colors.textMuted },
  starFilled: { color: colors.accent },
});
