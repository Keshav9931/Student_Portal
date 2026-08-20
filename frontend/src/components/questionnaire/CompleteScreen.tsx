import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { PrimaryButton } from './PrimaryButton';
import { colors } from '@/theme/colors';

export function CompleteScreen({ onContinue }: { onContinue: () => void }) {
  return (
    <View style={s.page}>
      <Text style={s.eyebrow}>ALL SET</Text>
      <View style={s.eyebrowTrack}>
        <View style={s.eyebrowFill} />
      </View>
      <View style={s.card}>
        <View style={s.icon}>
          <Text style={s.iconEmoji}>🎉</Text>
          <Text style={s.iconCaption}>WELCOME ABOARD</Text>
        </View>
        <Text style={s.title}>You're in.</Text>
        <Text style={s.sub}>
          Your profile's set up — we'll use this to point you at accommodation, jobs, and listings that actually
          fit.
        </Text>
        <PrimaryButton title="Continue" onPress={onContinue} />
      </View>
      <Text style={s.footer}>You can update these preferences anytime from your profile</Text>
    </View>
  );
}

const s = StyleSheet.create({
  page: { flexGrow: 1, padding: 24, paddingTop: 50, justifyContent: 'center' },
  eyebrow: { fontSize: 12, fontWeight: '700', color: colors.textMuted, letterSpacing: 1.5, marginBottom: 10 },
  eyebrowTrack: { height: 6, borderRadius: 6, backgroundColor: colors.onboardTrack, overflow: 'hidden', marginBottom: 28 },
  eyebrowFill: { height: '100%', width: '100%', backgroundColor: colors.onboardAccentEnd, borderRadius: 6 },
  card: { alignItems: 'center', paddingVertical: 12 },
  icon: {
    width: 96,
    height: 96,
    borderRadius: 48,
    borderWidth: 2,
    borderColor: colors.onboardAccentEnd,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 20,
  },
  iconEmoji: { fontSize: 26 },
  iconCaption: { fontSize: 8, fontWeight: '800', color: colors.onboardAccentEnd, letterSpacing: 0.5, marginTop: 2 },
  title: { fontSize: 30, fontWeight: '800', color: colors.text },
  sub: { fontSize: 15, color: colors.textMuted, textAlign: 'center', lineHeight: 23, marginTop: 12, marginBottom: 8 },
  footer: { textAlign: 'center', color: colors.textMuted, fontSize: 12, marginTop: 30 },
});
