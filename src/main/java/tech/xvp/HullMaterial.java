// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;

import java.io.IOException;
import java.util.Arrays;

/** Client-only override for the stock cube pass. SBW still selects skins and renders mesh passes. */
enum HullMaterial {
    M1E3("m1e3"), OBJECT_787("object_787"), KF51("kf51"), KURGANETS("kurganets_25");

    private final ResourceLocation texture;
    private RenderType original;
    private RenderType cutout;

    HullMaterial(String vehicle) {
        texture = ResourceLocation.tryParse(XvpMod.ID + ":textures/bedrock/vehicle/" + vehicle + ".png");
    }

    static void reload(ResourceManager manager) {
        for (var hull : values()) {
            boolean enabled = hull.isStockOpaque(manager);
            hull.original = enabled ? RenderType.entityTranslucent(hull.texture) : null;
            hull.cutout = enabled ? RenderType.entityCutoutNoCull(hull.texture) : null;
        }
    }

    private boolean isStockOpaque(ResourceManager manager) {
        var stack = manager.getResourceStack(texture);
        if (stack.size() != 1 || manager.getResource(texture.withSuffix(".mcmeta")).isPresent()) return false;
        // Check once on resource reload. Packs can override or filter out a lower-priority file.
        try (var stock = HullMaterial.class.getResourceAsStream("/assets/" + XvpMod.ID + "/" + texture.getPath());
             var selected = stack.get(0).open()) {
            if (stock == null) return false;
            byte[] bytes = stock.readAllBytes();
            if (!Arrays.equals(bytes, selected.readNBytes(bytes.length + 1))) return false;
            try (var image = NativeImage.read(bytes)) {
                for (int y = 0; y < image.getHeight(); y++) {
                    for (int x = 0; x < image.getWidth(); x++) {
                        int alpha = image.getPixelRGBA(x, y) >>> 24;
                        if (alpha != 0 && alpha != 255) return false;
                    }
                }
                return true;
            }
        } catch (IOException | IllegalArgumentException failure) {
            return false;
        }
    }

    MultiBufferSource forVehicle(VehicleEntity vehicle, MultiBufferSource output) {
        if (original == null || vehicle.isWreck() || ClientEventHandler.activeThermalImaging) return output;
        // RenderType factories are memoized. Pass every other texture and shader through unchanged.
        return requested -> output.getBuffer(requested == original ? cutout : requested);
    }
}
