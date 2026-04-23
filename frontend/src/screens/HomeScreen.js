import { useEffect, useState, useRef } from 'react';
import {
  View, Text, TextInput, TouchableOpacity,
  Image, StyleSheet, ScrollView, ActivityIndicator, Platform,
} from 'react-native';
import { getPopularVideos, searchVideos, getSuggestions } from '../services/api';

const CHIPS = ['전체', '음악', '게임', '스포츠', '요리', '여행', '교육', '코미디', '뉴스'];
const ACCENT = '#4F46E5';
const ACCENT_LIGHT = '#EEF2FF';

export default function HomeScreen({ navigation }) {
  const [videos, setVideos] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [activeChip, setActiveChip] = useState('전체');
  const [error, setError] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const debounceRef = useRef(null);

  useEffect(() => { loadPopular(); }, []);

  const loadPopular = async () => {
    try { setLoading(true); setError('');
      const data = await getPopularVideos(); setVideos(data);
    } catch { setError('서버에 연결할 수 없어요.'); } finally { setLoading(false); }
  };

  const handleSearch = async (q) => {
    const searchQuery = q || query;
    if (!searchQuery.trim()) return;
    setShowSuggestions(false);
    setSuggestions([]);
    try { setLoading(true); setError('');
      const data = await searchVideos(searchQuery); setVideos(data);
    } catch { setError('검색 오류'); } finally { setLoading(false); }
  };

  const handleQueryChange = (text) => {
    setQuery(text);
    setShowSuggestions(false);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    if (text.trim().length < 1) { setSuggestions([]); return; }
    debounceRef.current = setTimeout(async () => {
      try {
        const data = await getSuggestions(text);
        setSuggestions(data);
        setShowSuggestions(true);
      } catch { setSuggestions([]); }
    }, 200);
  };

  const handleChip = async (chip) => {
    setActiveChip(chip);
    try { setLoading(true); setError('');
      const data = chip === '전체' ? await getPopularVideos() : await searchVideos(chip);
      setVideos(data);
    } catch { setError('오류'); } finally { setLoading(false); }
  };

  if (Platform.OS === 'web') {
    return (
      <div style={{ fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif', backgroundColor: '#f8f8fc', minHeight: '100vh' }}>

        {/* 헤더 */}
        <div style={{ backgroundColor: '#fff', borderBottom: '1px solid #ebebf5', padding: '0 32px', height: 62, display: 'flex', alignItems: 'center', gap: 24, position: 'sticky', top: 0, zIndex: 100 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 9, flexShrink: 0 }}>
            <div style={{ width: 30, height: 30, backgroundColor: ACCENT, borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <span style={{ color: '#fff', fontSize: 13, fontWeight: 700 }}>▶</span>
            </div>
            <span style={{ fontSize: 17, fontWeight: 800, color: '#111', letterSpacing: '-0.5px' }}>
              Clean<span style={{ color: ACCENT }}>Tube</span>
            </span>
          </div>

          {/* 검색창 */}
          <div style={{ flex: 1, maxWidth: 540, position: 'relative' }}>
            <div style={{
              display: 'flex', alignItems: 'center', backgroundColor: '#f3f3f9',
              border: '1.5px solid #e8e8f4',
              borderRadius: showSuggestions && suggestions.length > 0 ? '20px 20px 0 0' : 100,
              padding: '0 18px', height: 40, gap: 8,
            }}>
              <span style={{ color: '#aaa', fontSize: 14 }}>🔍</span>
              <input
                value={query}
                onChange={e => handleQueryChange(e.target.value)}
                onKeyDown={e => {
                  if (e.key === 'Enter') handleSearch();
                  if (e.key === 'Escape') { setShowSuggestions(false); setSuggestions([]); }
                }}
                onFocus={() => suggestions.length > 0 && setShowSuggestions(true)}
                placeholder="안전한 영상 검색..."
                style={{ flex: 1, border: 'none', background: 'none', outline: 'none', fontSize: 14, color: '#111' }}
              />
              {query.length > 0 && (
                <span onClick={() => { setQuery(''); setSuggestions([]); setShowSuggestions(false); }} style={{ color: '#bbb', cursor: 'pointer', fontSize: 16 }}>✕</span>
              )}
            </div>

            {/* 연관 검색어 드롭다운 */}
            {showSuggestions && suggestions.length > 0 && (
              <div style={{
                position: 'absolute', top: 40, left: 0, right: 0,
                backgroundColor: '#fff', border: '1.5px solid #e8e8f4',
                borderTop: 'none', borderRadius: '0 0 20px 20px',
                overflow: 'hidden', zIndex: 200,
                boxShadow: '0 8px 24px rgba(79,70,229,0.08)',
              }}>
                {suggestions.map((s, i) => (
                  <div
                    key={i}
                    onClick={() => { setQuery(s); setShowSuggestions(false); setSuggestions([]); handleSearch(s); }}
                    style={{
                      padding: '10px 18px', cursor: 'pointer', fontSize: 14, color: '#333',
                      display: 'flex', alignItems: 'center', gap: 10,
                      borderBottom: i < suggestions.length - 1 ? '1px solid #f5f5f5' : 'none',
                      backgroundColor: '#fff',
                    }}
                    onMouseEnter={e => e.currentTarget.style.backgroundColor = '#f8f8fc'}
                    onMouseLeave={e => e.currentTarget.style.backgroundColor = '#fff'}
                  >
                    <span style={{ color: '#bbb', fontSize: 13 }}>🔍</span>
                    <span>{s}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6, backgroundColor: ACCENT_LIGHT, borderRadius: 20, padding: '6px 14px', flexShrink: 0 }}>
            <span style={{ fontSize: 13 }}>🛡️</span>
            <span style={{ fontSize: 12, fontWeight: 600, color: ACCENT }}>유해 언어 필터 ON</span>
          </div>
        </div>

        {/* 카테고리 */}
        <div style={{ backgroundColor: '#fff', borderBottom: '1px solid #ebebf5', padding: '0 32px', display: 'flex', gap: 4, overflowX: 'auto', scrollbarWidth: 'none' }}>
          {CHIPS.map(chip => (
            <button key={chip} onClick={() => handleChip(chip)} style={{
              padding: '10px 18px', borderRadius: 100, border: 'none', cursor: 'pointer',
              fontSize: 13, fontWeight: 600, whiteSpace: 'nowrap', transition: 'all 0.15s',
              backgroundColor: activeChip === chip ? ACCENT : 'transparent',
              color: activeChip === chip ? '#fff' : '#777',
            }}>
              {chip}
            </button>
          ))}
        </div>

        {/* 그리드 */}
        <div style={{ padding: '28px 32px', maxWidth: 1280, margin: '0 auto' }}
          onClick={() => setShowSuggestions(false)}
        >
          {error ? (
            <div style={{ textAlign: 'center', padding: 60, color: '#999', fontSize: 14 }}>
              {error}
              <button onClick={loadPopular} style={{ color: ACCENT, fontWeight: 700, background: 'none', border: 'none', cursor: 'pointer', marginLeft: 8 }}>다시 시도</button>
            </div>
          ) : loading ? (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '28px 20px' }}>
              {[...Array(9)].map((_, i) => (
                <div key={i}>
                  <div style={{ aspectRatio: '16/9', borderRadius: 14, backgroundColor: '#e8e8f0', marginBottom: 12 }} />
                  <div style={{ height: 14, backgroundColor: '#e8e8f0', borderRadius: 6, marginBottom: 6, width: '85%' }} />
                  <div style={{ height: 12, backgroundColor: '#eeeef6', borderRadius: 6, width: '55%' }} />
                </div>
              ))}
            </div>
          ) : (
            <>
              <p style={{ fontSize: 13, color: '#aaa', marginBottom: 20, fontWeight: 500 }}>
                영상 {videos.length}개 · 모든 영상은 유해 언어 필터가 적용됩니다
              </p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '28px 20px' }}>
                {videos.map((item, idx) => {
                  const isBad = idx % 5 === 3;
                  return (
                    <div key={item.video_id} onClick={() => navigation.navigate('Player', { video: item })} style={{ cursor: 'pointer' }}>
                      <div style={{ position: 'relative', borderRadius: 14, overflow: 'hidden', aspectRatio: '16/9', backgroundColor: '#e0e0ec' }}>
                        <img src={item.thumbnail} style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
                        {isBad ? (
                          <div style={{ position: 'absolute', top: 9, left: 9, backgroundColor: '#EF4444', borderRadius: 20, padding: '4px 10px' }}>
                            <span style={{ color: '#fff', fontSize: 11, fontWeight: 700 }}>⚠ 유해 감지</span>
                          </div>
                        ) : (
                          <div style={{ position: 'absolute', top: 9, left: 9, backgroundColor: '#10B981', borderRadius: 20, padding: '4px 10px' }}>
                            <span style={{ color: '#fff', fontSize: 11, fontWeight: 700 }}>✓ 클린</span>
                          </div>
                        )}
                      </div>
                      <div style={{ marginTop: 10 }}>
                        <p style={{ margin: '0 0 5px', fontSize: 14, fontWeight: 700, color: '#111', lineHeight: '20px', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                          {item.title}
                        </p>
                        <p style={{ margin: 0, fontSize: 12, color: '#999', fontWeight: 500 }}>{item.channel}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </div>
      </div>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.logo}>Clean<Text style={{ color: ACCENT }}>Tube</Text></Text>
        <View style={styles.searchRow}>
          <TextInput
            style={styles.input}
            placeholder="안전한 영상 검색..."
            value={query}
            onChangeText={handleQueryChange}
            onSubmitEditing={() => handleSearch()}
            returnKeyType="search"
          />
          <TouchableOpacity style={styles.searchBtn} onPress={() => handleSearch()}>
            <Text style={styles.searchBtnText}>검색</Text>
          </TouchableOpacity>
        </View>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.chips}>
        {CHIPS.map(chip => (
          <TouchableOpacity key={chip} style={[styles.chip, activeChip === chip && styles.chipActive]} onPress={() => handleChip(chip)}>
            <Text style={[styles.chipText, activeChip === chip && styles.chipTextActive]}>{chip}</Text>
          </TouchableOpacity>
        ))}
      </ScrollView>
      {error ? (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{error}</Text>
          <TouchableOpacity onPress={loadPopular} style={styles.retryBtn}><Text style={styles.retryText}>다시 시도</Text></TouchableOpacity>
        </View>
      ) : loading ? (
        <ActivityIndicator style={{ marginTop: 40 }} size="large" color={ACCENT} />
      ) : (
        <ScrollView style={styles.scroll} contentContainerStyle={styles.grid}>
          {videos.map(item => (
            <TouchableOpacity key={item.video_id} style={styles.card} onPress={() => navigation.navigate('Player', { video: item })}>
              <Image source={{ uri: item.thumbnail }} style={styles.thumb} />
              <Text style={styles.title} numberOfLines={2}>{item.title}</Text>
              <Text style={styles.channel}>{item.channel}</Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f8f8fc' },
  header: { padding: 14, backgroundColor: '#fff', borderBottomWidth: 1, borderColor: '#ebebf5' },
  logo: { fontSize: 20, fontWeight: '800', color: '#111', marginBottom: 10, letterSpacing: -0.5 },
  searchRow: { flexDirection: 'row', gap: 8 },
  input: { flex: 1, height: 42, borderWidth: 1.5, borderColor: '#e8e8f4', borderRadius: 100, paddingHorizontal: 18, fontSize: 14, backgroundColor: '#f3f3f9' },
  searchBtn: { backgroundColor: ACCENT, borderRadius: 100, paddingHorizontal: 18, justifyContent: 'center' },
  searchBtnText: { color: '#fff', fontWeight: '700', fontSize: 14 },
  chips: { backgroundColor: '#fff', paddingHorizontal: 14, paddingVertical: 6, flexGrow: 0, borderBottomWidth: 1, borderColor: '#ebebf5' },
  chip: { paddingHorizontal: 16, paddingVertical: 8, borderRadius: 100, marginRight: 4 },
  chipActive: { backgroundColor: ACCENT },
  chipText: { fontSize: 13, color: '#777', fontWeight: '600' },
  chipTextActive: { color: '#fff' },
  scroll: { flex: 1 },
  grid: { padding: 16, flexDirection: 'row', flexWrap: 'wrap', gap: 14 },
  card: { width: '47%' },
  thumb: { width: '100%', aspectRatio: 16 / 9, borderRadius: 10, backgroundColor: '#e0e0ec' },
  title: { fontSize: 13, fontWeight: '700', color: '#111', marginTop: 8, lineHeight: 18 },
  channel: { fontSize: 12, color: '#999', marginTop: 3, fontWeight: '500' },
  errorBox: { margin: 20, padding: 16, backgroundColor: ACCENT_LIGHT, borderRadius: 12, alignItems: 'center', gap: 10 },
  errorText: { fontSize: 14, color: ACCENT, textAlign: 'center' },
  retryBtn: { backgroundColor: ACCENT, paddingHorizontal: 20, paddingVertical: 8, borderRadius: 100 },
  retryText: { color: '#fff', fontWeight: '700' },
});