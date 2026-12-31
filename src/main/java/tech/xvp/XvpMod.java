// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.api.event.RegisterContainersEvent;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Registers the vehicle types and their SBW creative inventory containers. */
@Mod(XvpMod.ID)
public final class XvpMod {
    public static final String ID = "xvp";
    private static final DeferredRegister<EntityType<?>> TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, ID);

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> KURGANETS =
            vehicle("kurganets_25", 3.9f, 2.1f);
    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> BORSUK =
            vehicle("borsuk", 3.4f, 2.13f);
    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> MI_35M =
            vehicle("mi_35m", 3.3f, 3.8f);

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> RAH_66 = comanche("rah_66");
    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> MV75 =
            TYPES.register("mv_75a", () -> EntityType.Builder
                    .<VehicleEntity>of(Mv75::new, MobCategory.MISC)
                    .sized(3.5f, 3.6f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":mv_75a"));

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> HAWK =
            TYPES.register("osprey_hawk", () -> EntityType.Builder
                    .<VehicleEntity>of(OspreyHawk::new, MobCategory.MISC)
                    .sized(3.6f, 4.25f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":osprey_hawk"));
    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> V22 =
            TYPES.register("v_22", () -> EntityType.Builder
                    .<VehicleEntity>of(Osprey::new, MobCategory.MISC)
                    .sized(3.6f, 4.25f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":v_22"));
    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> COMANCHE_BEAST = comanche("comanche_beast");

    private static DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> comanche(String path) {
        return TYPES.register(path, () -> EntityType.Builder
                    .<VehicleEntity>of(Comanche::new, MobCategory.MISC)
                    .sized(2.6f, 3.2f)
                    .setTrackingRange(512)
                    .setUpdateInterval(1)
                    .fireImmune()
                    .build(ID + ":" + path));
    }

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> ZBD_100 =
            TYPES.register("zbd_100", () -> EntityType.Builder
                    .<VehicleEntity>of(Zbd100::new, MobCategory.MISC)
                    .sized(3.46f, 2.1f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":zbd_100"));

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> F35B =
            TYPES.register("f_35b", () -> EntityType.Builder
                    .<VehicleEntity>of(F35B::new, MobCategory.MISC)
                    .sized(3.6f, 3.55f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":f_35b"));

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> LY1 =
            TYPES.register("ly_1", () -> EntityType.Builder
                    .<VehicleEntity>of(Ly1::new, MobCategory.MISC)
                    .sized(3.87f, 3.35f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":ly_1"));

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> M1E3 =
            TYPES.register("m1e3", () -> EntityType.Builder
                    .<VehicleEntity>of(M1E3::new, MobCategory.MISC)
                    .sized(3.67f, 2.5f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":m1e3"));

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> OBJECT_787 =
            TYPES.register("object_787", () -> EntityType.Builder
                    .<VehicleEntity>of(Object787::new, MobCategory.MISC)
                    .sized(3.65f, 2.45f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":object_787"));

    static final DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> KF51 =
            TYPES.register("kf51", () -> EntityType.Builder
                    .<VehicleEntity>of(Kf51::new, MobCategory.MISC)
                    .sized(3.7f, 2.5f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":kf51"));

    static final DeferredHolder<EntityType<?>, EntityType<GuidedBomb>> JDAM = bomb("jdam", .38f);
    static final DeferredHolder<EntityType<?>, EntityType<GuidedBomb>> SDB2 = bomb("sdb2", .27f);

    private static DeferredHolder<EntityType<?>, EntityType<GuidedBomb>> bomb(String name, float size) {
        return TYPES.register(name, () -> EntityType.Builder
                .<GuidedBomb>of(GuidedBomb::new, MobCategory.MISC)
                .sized(size, size).setTrackingRange(512).setUpdateInterval(1)
                .fireImmune().build(ID + ":" + name));
    }

    static final DeferredHolder<EntityType<?>, EntityType<LoiteringMunition>> LOITERING =
            TYPES.register("loitering_munition", () -> EntityType.Builder
                    .<LoiteringMunition>of(LoiteringMunition::new, MobCategory.MISC)
                    .sized(.22f, .22f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":loitering_munition"));

    static final DeferredHolder<EntityType<?>, EntityType<HeavyDrone>> DRONE =
            TYPES.register("heavy_drone", () -> EntityType.Builder
                    .<HeavyDrone>of(HeavyDrone::new, MobCategory.MISC)
                    .sized(.55f, .3f).setTrackingRange(512).setUpdateInterval(1)
                    .fireImmune().build(ID + ":heavy_drone"));

    public XvpMod(IEventBus bus) {
        TYPES.addAlias(ResourceLocation.fromNamespaceAndPath(ID, "abd_100"), ZBD_100.getId());
        bus.addListener(Osprey::registerControls);
        TYPES.register(bus);
        bus.addListener(XvpMod::setup);
    }

    /** The registry path must match the filename of both SBW vehicle definitions. */
    private static DeferredHolder<EntityType<?>, EntityType<VehicleEntity>> vehicle(
            String path, float width, float height) {
        return TYPES.register(path, () -> EntityType.Builder
                .<VehicleEntity>of(XvpVehicle::new, MobCategory.MISC)
                .sized(width, height)
                .setTrackingRange(512)
                .setUpdateInterval(1)
                .fireImmune()
                .build(ID + ":" + path));
    }

    private static void setup(FMLCommonSetupEvent event) {
        // SBW resolves the holders when adding containers, after registry binding.
        event.enqueueWork(() -> {
            RegisterContainersEvent containers = new RegisterContainersEvent();
            containers.add(KURGANETS);
            containers.add(BORSUK);
            containers.add(MI_35M);
            containers.add(RAH_66);
            containers.add(ZBD_100);
            containers.add(KF51);
            containers.add(OBJECT_787);
            containers.add(M1E3);
            containers.add(F35B);
            containers.add(LY1);
            containers.add(V22);
            containers.add(HAWK);
        });
    }
}
