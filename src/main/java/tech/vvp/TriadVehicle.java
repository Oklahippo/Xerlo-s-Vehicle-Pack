package tech.vvp;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.block.entity.ChargingStationBlockEntity;
import com.atsuishio.superbwarfare.block.entity.CreativeChargingStationBlockEntity;
import com.atsuishio.superbwarfare.tools.ProjectileCalculator;
import net.minecraft.network.syncher.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.*;
import net.minecraft.util.Mth;

public final class TriadVehicle extends VehicleEntity {
    static final EntityDataAccessor<Boolean> SERVICE = SynchedEntityData.defineId(TriadVehicle.class, EntityDataSerializers.BOOLEAN);
    float doors, previousDoors;
    private int missed;
    public TriadVehicle(EntityType<?> type,Level level){super(type,level);}
    @Override protected void defineSynchedData(SynchedEntityData.Builder b){
        super.defineSynchedData(b);
        b.define(SERVICE,false);
    }
    private boolean inRange(){
        int radius=Math.max(ChargingStationBlockEntity.CHARGE_RADIUS,CreativeChargingStationBlockEntity.CHARGE_RADIUS);
        AABB bounds=getBoundingBox().inflate(radius+1);
        for(int x=Mth.floor(bounds.minX)>>4;x<=Mth.floor(bounds.maxX)>>4;x++){
            for(int z=Mth.floor(bounds.minZ)>>4;z<=Mth.floor(bounds.maxZ)>>4;z++){
                var chunk=level().getChunkSource().getChunkNow(x,z);
                if(chunk==null)continue;
                for(var block:chunk.getBlockEntities().values()){
                    int r=block instanceof CreativeChargingStationBlockEntity?CreativeChargingStationBlockEntity.CHARGE_RADIUS:
                        block instanceof ChargingStationBlockEntity?ChargingStationBlockEntity.CHARGE_RADIUS:-1;
                    if(r>=0 && !block.isRemoved() && new AABB(block.getBlockPos()).inflate(r).intersects(getBoundingBox()))return true;
                }
            }
        }
        return false;
    }
    @Override public void tick(){
        super.tick();
        if(!level().isClientSide){
            if(isWreck()||getDeltaMovement().lengthSqr()>.0025)entityData.set(SERVICE,false);
            else if((tickCount+getId())%5==0){
                if(inRange()){missed=0;entityData.set(SERVICE,true);}
                else if(++missed>=2)entityData.set(SERVICE,false);
            }
        }
        previousDoors=doors;
        doors=Mth.clamp(doors+(entityData.get(SERVICE)?1:-1),0,30);
    }
    @Override public Vec3 getZoomPos(Entity e,float t){
        if(getType()==VvpMod.M.get() && getSeatIndex(e)==1){
            var a=getBarrelTransform(t).transformPosition(0,.09,1.41,new org.joml.Vector3d());
            return new Vec3(a.x,a.y,a.z);
        }
        return super.getZoomPos(e,t);
    }
    int lastTick=-1, lastIndex;
    Vec3 impact;
    @Override public Vec3 getShootDirectionForHud(Entity e,float t){
        int idx=getWeaponIndex(0);
        if(level().isClientSide && getType()!=VvpMod.M.get() && getSeatIndex(e)==0 && idx<2){
            Vec3 start=getShootPosForHud(e,t);
            if(lastTick!=tickCount || idx!=lastIndex){
                lastTick=tickCount;lastIndex=idx;
                impact=ProjectileCalculator.calculatePreciseImpactPoint(level(),start,getShootVec(e,t),getProjectileVelocity(e),-Math.abs(getProjectileGravity(e)));
            }
            if(impact!=null && impact.distanceToSqr(start)>1)return impact.subtract(start).normalize();
        }
        return super.getShootDirectionForHud(e,t);
    }
}
