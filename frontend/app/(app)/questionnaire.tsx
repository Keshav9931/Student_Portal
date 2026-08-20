import React, { useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { getNextQuestion, submitAnswer, Question, Progress } from '@/api/questionnaireApi';
import { getErrorMessage } from '@/api/client';
import { colors } from '@/theme/colors';
import { QuestionnaireProgressHeader } from '@/components/questionnaire/QuestionnaireProgressHeader';
import { ChoiceInput } from '@/components/questionnaire/ChoiceInput';
import { RangeStepperInput } from '@/components/questionnaire/RangeStepperInput';
import { RatingScaleInput } from '@/components/questionnaire/RatingScaleInput';
import { StarRatingInput } from '@/components/questionnaire/StarRatingInput';
import { TextQuestionInput } from '@/components/questionnaire/TextQuestionInput';
import { QuestionnaireFooterRow } from '@/components/questionnaire/QuestionnaireFooterRow';
import { PrimaryButton } from '@/components/questionnaire/PrimaryButton';
import { CompleteScreen } from '@/components/questionnaire/CompleteScreen';

function defaultValueFor(q: Question | null | undefined) {
  if (!q) return '';
  if (q.question_type === 'multi_choice') return [];
  if (q.question_type === 'range') return Number(q.config.min ?? 0);
  if (q.question_type === 'rating') return Number(q.config.min ?? 1);
  return '';
}

export default function Questionnaire() {
  const [q, setQ] = useState<Question | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [value, setValue] = useState<any>('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    try {
      setLoading(true);
      setError('');
      const p = await getNextQuestion();
      setProgress(p);
      setQ(p.next_question || null);
      setValue(defaultValueFor(p.next_question));
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const advance = async (submitValue: any) => {
    if (!q) return;
    try {
      setSaving(true);
      setError('');
      const r = await submitAnswer(q.id, submitValue);
      setProgress((x) =>
        x
          ? {
              ...x,
              current_question_order: r.next_question?.display_order || x.total_questions,
              is_complete: r.is_complete,
              next_question: r.next_question,
            }
          : null
      );
      if (r.is_complete) {
        setQ(null);
        return;
      }
      const nq = r.next_question || null;
      setQ(nq);
      setValue(defaultValueFor(nq));
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setSaving(false);
    }
  };

  const next = async () => {
    if (!q) return;
    if (q.is_required && (value === '' || value == null || (Array.isArray(value) && value.length === 0))) {
      setError('Please answer this question.');
      return;
    }
    await advance(value);
  };

  const skip = async () => {
    if (!q) return;
    await advance(q.question_type === 'multi_choice' ? [] : null);
  };

  if (loading) {
    return (
      <View style={s.center}>
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  if (error && !q) {
    return (
      <View style={s.center}>
        <Text style={s.errorCenter}>{error}</Text>
        <PrimaryButton title="Try Again" onPress={load} />
      </View>
    );
  }

  if (progress?.is_complete && !q) {
    return <CompleteScreen onContinue={() => router.replace('/(app)/dashboard')} />;
  }

  const total = progress?.total_questions || 1;
  const isLast = (q?.display_order || 0) === total;
  const ratingStyle = q?.config?.style;

  return (
    <ScrollView contentContainerStyle={s.container}>
      <QuestionnaireProgressHeader current={q?.display_order || 1} total={total} />
      {q ? (
        <>
          <Text style={s.questionLabel}>QUESTION {q.display_order}</Text>
          <Text style={s.prompt}>{q.prompt_text}</Text>
          {q.help_text ? <Text style={s.help}>{q.help_text}</Text> : null}

          <View style={s.input}>
            {q.question_type === 'choice' || q.question_type === 'multi_choice' ? (
              <ChoiceInput question={q} value={value} onChange={setValue} />
            ) : q.question_type === 'range' ? (
              <RangeStepperInput question={q} value={value} onChange={setValue} />
            ) : q.question_type === 'rating' && ratingStyle === 'stars' ? (
              <StarRatingInput
                value={value}
                onChange={setValue}
                min={Number(q.config.min ?? 1)}
                max={Number(q.config.max ?? 5)}
              />
            ) : q.question_type === 'rating' ? (
              <RatingScaleInput
                value={value}
                onChange={setValue}
                min={Number(q.config.min ?? 1)}
                max={Number(q.config.max ?? 5)}
                lowLabel={q.config.low_label}
                highLabel={q.config.high_label}
              />
            ) : (
              <TextQuestionInput value={value} onChange={setValue} placeholder={q.config.placeholder} />
            )}
          </View>

          {error ? <Text style={s.error}>{error}</Text> : null}

          <QuestionnaireFooterRow
            onNext={next}
            onSkip={skip}
            showSkip={!q.is_required}
            loading={saving}
            nextLabel={isLast ? 'Finish' : 'Next'}
          />

          <Text style={s.foot}>Takes about a minute · You can always update this later</Text>
        </>
      ) : null}
    </ScrollView>
  );
}

const s = StyleSheet.create({
  container: { flexGrow: 1, padding: 24, paddingTop: 50, backgroundColor: colors.onboardBackground },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
    backgroundColor: colors.onboardBackground,
  },
  questionLabel: {
    fontSize: 11,
    fontWeight: '800',
    color: colors.onboardLabel,
    letterSpacing: 1.2,
    marginBottom: 8,
  },
  prompt: { fontSize: 26, fontWeight: '800', lineHeight: 33, color: colors.text },
  help: { fontSize: 14, lineHeight: 21, color: colors.textMuted, marginTop: 10 },
  input: { marginTop: 26 },
  error: { color: colors.danger, fontSize: 13, marginTop: 12 },
  errorCenter: { color: colors.danger, fontSize: 14, marginBottom: 12, textAlign: 'center' },
  foot: { textAlign: 'center', color: colors.textMuted, fontSize: 12, marginTop: 24 },
});
