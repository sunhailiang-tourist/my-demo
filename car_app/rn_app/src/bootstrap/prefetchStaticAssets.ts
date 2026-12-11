import { Image } from 'react-native';

export type PrefetchRemoteImagesResult =
  | { ok: true }
  | { ok: false; failedUris: string[] };

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Prefetches every URL in parallel into the RN image cache via `Image.prefetch`.
 * **All** must succeed within `perUriTimeoutMs`, or the batch fails (caller retries).
 *
 * Uses `react-native` only so Expo Go / builds without `expo-image` native code still work.
 * To use `expo-image` again, run `npx expo run:android` after `expo install expo-image` so the
 * native module is linked.
 */
export async function prefetchRemoteImagesStrict(
  uris: string[],
  perUriTimeoutMs: number,
): Promise<PrefetchRemoteImagesResult> {
  if (uris.length === 0) return { ok: true };

  const outcomes = await Promise.all(
    uris.map(async (uri): Promise<{ uri: string; ok: boolean }> => {
      try {
        const prefetchOne = Image.prefetch(uri).then(
          (ok) => ok === true,
          () => false,
        );
        const success = await Promise.race([
          prefetchOne,
          delay(perUriTimeoutMs).then(() => false),
        ]);
        return { uri, ok: success === true };
      } catch {
        return { uri, ok: false };
      }
    }),
  );

  const failedUris = outcomes.filter((o) => !o.ok).map((o) => o.uri);
  if (failedUris.length > 0) return { ok: false, failedUris };
  return { ok: true };
}
