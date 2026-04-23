import { useEffect, useState } from 'react';
import { View, Text, StyleSheet, SafeAreaView, ActivityIndicator, TouchableOpacity, Platform } from 'react-native';
import { getCaptions, analyzeVideo } from '../services/api';

const ACCENT = '#4F46E5';
const ACCENT_LIGHT = '#EEF2FF';

export default function PlayerScreen({ route, navigation }) {
  const { video } = route.params;
  const [muteIntervals, setMuteIntervals] = useState([]);
  const [captions, setCaptions] = useState([]);
  const [analyzing, setAnalyzing] = useState(true);

  useEffect(() => { loadAnalysis(); }, []);

  const loadAnalysis = async () => {
    try {
      const captionData = await getCaptions(video.video_id);
      console.log('=== 자막 데이터 ===');
      console.log(`총 ${captionData.count}개 자막`);
      captionData.captions.forEach(c => {
        console.log(`[${c.start}s ~ ${c.end}s] ${c.text}`);
      });
      setCaptions(captionData.captions);

      const data = await analyzeVideo(video.video_id);
      setMuteIntervals(data.mute_intervals);
    } catch (e) {
      console.error('자막 로딩 실패:', e);
    } finally {
      setAnalyzing(false);
    }
  };

  if (Platform.OS === 'web') {
    return (
      <div style={{ fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif', backgroundColor: '#f8f8fc', minHeight: '100vh' }}>

        {/* 헤더 */}
        <div style={{ backgroundColor: '#fff', borderBottom: '1px solid #ebebf5', padding: '0 32px', height: 62, display: 'flex', alignItems: 'center', gap: 16, position: 'sticky', top: 0, zIndex: 100 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 9, flexShrink: 0 }}>
            <div style={{ width: 30, height: 30, backgroundColor: ACCENT, borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <span style={{ color: '#fff', fontSize: 13, fontWeight: 700 }}>▶</span>
            </div>
            <span style={{ fontSize: 17, fontWeight: 800, color: '#111', letterSpacing: '-0.5px' }}>
              Clean<span style={{ color: ACCENT }}>Tube</span>
            </span>
          </div>
          <button
            onClick={() => navigation.goBack()}
            style={{ background: 'none', border: '1.5px solid #ebebf5', borderRadius: 100, color: '#555', fontSize: 13, fontWeight: 600, cursor: 'pointer', padding: '6px 16px' }}
          >
            ← 뒤로
          </button>
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6, backgroundColor: ACCENT_LIGHT, borderRadius: 20, padding: '6px 14px', flexShrink: 0 }}>
            <span style={{ fontSize: 13 }}>🛡️</span>
            <span style={{ fontSize: 12, fontWeight: 600, color: ACCENT }}>유해 언어 필터 ON</span>
          </div>
        </div>

        {/* 본문 */}
        <div style={{ maxWidth: 1280, margin: '0 auto', padding: '28px 32px', display: 'grid', gridTemplateColumns: '1fr 380px', gap: 28 }}>

          {/* 왼쪽 - 플레이어 */}
          <div>
            <div style={{ width: '100%', aspectRatio: '16/9', backgroundColor: '#000', borderRadius: 16, overflow: 'hidden', maxHeight: '56vh' }}>
              <iframe
                src={`https://www.youtube.com/embed/${video.video_id}?autoplay=1&rel=0`}
                style={{ width: '100%', height: '100%', border: 'none' }}
                allowFullScreen
                allow="autoplay; encrypted-media"
              />
            </div>

            <div style={{ marginTop: 16 }}>
              <p style={{ margin: '0 0 8px', fontSize: 18, fontWeight: 800, color: '#111', letterSpacing: '-0.3px', lineHeight: '26px' }}>
                {video.title}
              </p>
              <p style={{ margin: '0 0 14px', fontSize: 13, color: '#999', fontWeight: 500 }}>{video.channel}</p>

              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                {analyzing ? (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, backgroundColor: ACCENT_LIGHT, borderRadius: 20, padding: '6px 14px' }}>
                    <div style={{ width: 10, height: 10, borderRadius: '50%', backgroundColor: ACCENT, animation: 'pulse 1s infinite' }} />
                    <span style={{ fontSize: 12, fontWeight: 600, color: ACCENT }}>유해 구간 분석 중...</span>
                  </div>
                ) : muteIntervals.length > 0 ? (
                  <div style={{ backgroundColor: '#FEF2F2', borderRadius: 20, padding: '6px 14px' }}>
                    <span style={{ fontSize: 12, fontWeight: 700, color: '#EF4444' }}>⚠ 유해 구간 {muteIntervals.length}개 감지됨</span>
                  </div>
                ) : (
                  <div style={{ backgroundColor: '#ECFDF5', borderRadius: 20, padding: '6px 14px' }}>
                    <span style={{ fontSize: 12, fontWeight: 700, color: '#10B981' }}>✓ 클린 영상</span>
                  </div>
                )}
                <div style={{ backgroundColor: '#f3f3f9', borderRadius: 20, padding: '6px 14px' }}>
                  <span style={{ fontSize: 12, fontWeight: 600, color: '#777' }}>자막 {captions.length}개</span>
                </div>
              </div>
            </div>
          </div>

          {/* 오른쪽 - 자막 목록 */}
          <div style={{ backgroundColor: '#fff', borderRadius: 16, border: '1px solid #ebebf5', overflow: 'hidden' }}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid #ebebf5', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: 14, fontWeight: 700, color: '#111' }}>자막 목록</span>
              <span style={{ fontSize: 12, color: '#aaa' }}>{captions.length}개</span>
            </div>
            <div style={{ overflowY: 'auto', height: 'calc(56vh - 60px)' }}>
              {analyzing ? (
                <div style={{ padding: 32, textAlign: 'center', color: '#aaa', fontSize: 13 }}>분석 중...</div>
              ) : captions.length === 0 ? (
                <div style={{ padding: 32, textAlign: 'center' }}>
                  <p style={{ color: '#aaa', fontSize: 13, margin: 0 }}>자막을 찾을 수 없어요</p>
                </div>
              ) : (
                captions.map((c, i) => {
                  const isBad = muteIntervals.some(([s, e]) => c.start >= s && c.end <= e);
                  return (
                    <div key={i} style={{
                      padding: '12px 20px',
                      borderBottom: '1px solid #f5f5f5',
                      backgroundColor: isBad ? '#FEF2F2' : '#fff',
                    }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                        <span style={{ fontSize: 11, fontWeight: 600, color: '#aaa', fontFamily: 'monospace' }}>
                          {c.start}s
                        </span>
                        {isBad && (
                          <span style={{ fontSize: 10, fontWeight: 700, color: '#EF4444', backgroundColor: '#FEE2E2', padding: '1px 6px', borderRadius: 10 }}>유해</span>
                        )}
                      </div>
                      <p style={{ margin: 0, fontSize: 13, color: isBad ? '#EF4444' : '#333', lineHeight: '18px' }}>{c.text}</p>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <TouchableOpacity style={styles.back} onPress={() => navigation.goBack()}>
        <Text style={styles.backText}>← 뒤로</Text>
      </TouchableOpacity>
      <View style={styles.info}>
        <Text style={styles.title}>{video.title}</Text>
        <Text style={styles.channel}>{video.channel}</Text>
        {analyzing ? (
          <View style={styles.badge}>
            <ActivityIndicator size="small" color={ACCENT} />
            <Text style={[styles.badgeText, { color: ACCENT }]}>분석 중...</Text>
          </View>
        ) : muteIntervals.length > 0 ? (
          <View style={[styles.badge, { backgroundColor: '#FEF2F2' }]}>
            <Text style={[styles.badgeText, { color: '#EF4444' }]}>⚠ 유해 구간 {muteIntervals.length}개</Text>
          </View>
        ) : (
          <View style={[styles.badge, { backgroundColor: '#ECFDF5' }]}>
            <Text style={[styles.badgeText, { color: '#10B981' }]}>✓ 클린 영상</Text>
          </View>
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f8f8fc' },
  back: { padding: '14px 32px', backgroundColor: '#fff', borderBottomWidth: 1, borderColor: '#ebebf5' },
  backText: { fontSize: 14, color: ACCENT, fontWeight: '600' },
  info: { padding: 20 },
  title: { fontSize: 18, fontWeight: '800', color: '#111', lineHeight: 26, marginBottom: 6 },
  channel: { fontSize: 13, color: '#999', fontWeight: '500', marginBottom: 14 },
  badge: { alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center', gap: 6, backgroundColor: ACCENT_LIGHT, paddingHorizontal: 14, paddingVertical: 6, borderRadius: 100 },
  badgeText: { fontSize: 12, fontWeight: '700' },
});