// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp.mixin;

import com.atsuishio.superbwarfare.client.RenderHelper;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import tech.xvp.Ly1;

/** Skip only the TV surround. SBW still draws the reticle, compass and weapon readouts. */
@Mixin(value = RenderHelper.class, remap = false)
public abstract class Ly1HudMixin {
    @Inject(method = "preciseBlit(Lnet/minecraft/client/gui/GuiGraphics;Lnet/minecraft/resources/ResourceLocation;FFFFFFFFF)V",
            at = @At("HEAD"), cancellable = true)
    private static void xvp$drawFrame(GuiGraphics gui, ResourceLocation texture, float x, float y, float z,
                                      float u, float v, float width, float height, float atlasWidth, float atlasHeight,
                                      CallbackInfo callback) {
        if (!"textures/overlay/vehicle/land/tv_frame.png".equals(texture.getPath())) return;
        var player = Minecraft.getInstance().player;
        if (player != null && player.getVehicle() instanceof Ly1 truck && truck.getSeatIndex(player) == 0) {
            callback.cancel();
        }
    }
}
