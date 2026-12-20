// SPDX-License-Identifier: GPL-3.0-only
import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;

/** Pack both Blockbench materials into SBW's single atlas. Poly meshes use alpha cutout. */
class ComancheAtlas {
    public static void main(String[] args) throws Exception {
        var atlas = new BufferedImage(1024, 512, BufferedImage.TYPE_INT_ARGB);
        for (int i = 0; i < 2; i++) {
            var texture = ImageIO.read(new File(args[i]));
            for (int y = 0; y < 512; y++) {
                for (int x = 0; x < 512; x++) {
                    int pixel = texture.getRGB(x, y);
                    if (i == 1) pixel = (pixel >>> 24) >= 90 ? pixel | 0xff000000 : 0;
                    atlas.setRGB(i * 512 + x, y, pixel);
                }
            }
        }
        ImageIO.write(atlas, "png", new File(args[2]));
    }
}
