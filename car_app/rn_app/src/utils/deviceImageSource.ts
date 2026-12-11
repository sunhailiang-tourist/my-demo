import type { ImageSourcePropType } from 'react-native';

/** Catalog 设备图：本地 `require` 或（遗留）远程 `uri` 字符串。 */
export function deviceImageSource(image: ImageSourcePropType): ImageSourcePropType {
  return typeof image === 'string' ? { uri: image } : image;
}
