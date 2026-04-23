import axios from 'axios';

const BASE_URL = 'http://localhost:8000/api';

const api = axios.create({ baseURL: BASE_URL });

export const getPopularVideos = async () => {
  const res = await api.get('/popular');
  return res.data.items;
};

export const searchVideos = async (query) => {
  const res = await api.get('/search', { params: { q: query } });
  return res.data.items;
};

export const analyzeVideo = async (videoId) => {
  const res = await api.get(`/video/${videoId}/analyze`);
  return res.data;
};

export const getSuggestions = async (query) => {
  const res = await api.get('/suggest', { params: { q: query } });
  return res.data.suggestions;
};

export const getCaptions = async (videoId) => {
  const res = await api.get(`/video/${videoId}/captions`);
  return res.data;
};