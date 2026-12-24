package tech.xvp.mixin;

import com.atsuishio.superbwarfare.client.overlay.weapon.HelicopterHud;
import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import tech.xvp.Client;

@Mixin(value = HelicopterHud.class, remap = false)
public abstract class TransportHudMixin {
    @Redirect(method = "render", at = @At(value = "INVOKE",
            target = "Lcom/atsuishio/superbwarfare/entity/vehicle/base/VehicleEntity;getGunData(I)Lcom/atsuishio/superbwarfare/data/gun/GunData;"))
    private GunData xvp$flightInstruments(VehicleEntity vehicle, int seat) {
        GunData data = vehicle.getGunData(seat);
        return data == null && Client.transportPilot(vehicle, seat) ? GunData.from(ItemStack.EMPTY) : data;
    }
}
