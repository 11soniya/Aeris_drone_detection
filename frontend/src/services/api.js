/**
 * @typedef {{id:number, state:string, visible:boolean, confidence:number,
 * bbox:number[], center:number[], trajectory:{speed:number, direction:number,
 * history:number[][], predicted:number[][], velocity:number[], horizon:number}}} Target
 */
export async function api(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60000);
  try {
    const response = await fetch('/api' + path, { ...options, signal: controller.signal,
      headers: options.body instanceof FormData ? options.headers : { 'Content-Type': 'application/json', ...options.headers } });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The request could not be completed.');
    return data;
  } catch (error) {
    if (error.name === 'AbortError') throw new Error('The request timed out. Check the backend and try again.');
    throw error;
  } finally { clearTimeout(timeout); }
}
export const action = (id, name) => api('/targets/' + id + '/' + name, { method: 'POST' });
export const startVideo = (mode, uploadId, cameraIndex=0) => api('/video/start', {
  method:'POST', body:JSON.stringify({mode, upload_id:uploadId, camera_index:cameraIndex}),
});

