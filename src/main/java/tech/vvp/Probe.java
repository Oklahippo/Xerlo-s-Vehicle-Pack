package tech.vvp;
import net.minecraft.client.Minecraft;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.api.distmarker.Dist;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
@EventBusSubscriber(modid="triad",value=Dist.CLIENT)
public final class Probe {
 
 static int tick=0;
 @SubscribeEvent public static void onJoin(net.neoforged.neoforge.event.entity.EntityJoinLevelEvent event){
  if(!event.getLevel().isClientSide() && event.getEntity().getType().toString().contains("superbwarfare"))System.out.println("TRIAD JOIN "+event.getEntity().getType());
 }
 @SubscribeEvent public static void drive(net.neoforged.neoforge.event.tick.EntityTickEvent.Pre event){
  if(event.getEntity() instanceof VehicleEntity v && v.getFirstPassenger()!=null && tick>500){
    v.processInput((short)4);
    if(!v.level().isClientSide() && tick%20==12)System.out.println("TRIAD SERVER MOVE "+v.position()+" power="+v.getPower()+" energy="+v.getEnergy());
  }
 }

 @SubscribeEvent public static void tick(ClientTickEvent.Post e){
  var mc=Minecraft.getInstance();
  if(mc.level==null||mc.player==null||mc.getSingleplayerServer()==null)return;
  tick++;
  if(tick==50){mc.options.hideGui=true;
   var server=mc.getSingleplayerServer();
   server.execute(()->{
    var p=server.getPlayerList().getPlayers().getFirst();var w=p.serverLevel();
    p.stopRiding();for(var ent:w.getEntitiesOfClass(VehicleEntity.class,new net.minecraft.world.phys.AABB(-50,80,-50,50,150,50)))ent.discard();w.setDayTime(1000);for(int x=-25;x<26;x++)for(int z=-5;z<42;z++)w.setBlockAndUpdate(new net.minecraft.core.BlockPos(x,88,z),net.minecraft.world.level.block.Blocks.SMOOTH_STONE.defaultBlockState());p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
    p.getAbilities().flying=true;p.onUpdateAbilities();p.teleportTo(-11,90,24);p.setYRot(0);
    int i=-1;
    for(var h:java.util.List.of(VvpMod.K,VvpMod.B,VvpMod.M)){
     VehicleEntity v=h.get().create(w);v.moveTo(i++*11,89.1,16,180,0);v.setNoGravity(false);
     w.addFreshEntity(v);
     w.setBlockAndUpdate(new net.minecraft.core.BlockPos((i-1)*11,88,20),com.atsuishio.superbwarfare.init.ModBlocks.CHARGING_STATION.get().defaultBlockState());
     if(h.get()==VvpMod.M.get())System.out.println("SHARED "+(v.getGunData(0,1)==v.getGunData(1,1)));
v.setEnergy(4000000);v.setItem(0,new net.minecraft.world.item.ItemStack(com.atsuishio.superbwarfare.init.ModItems.CREATIVE_AMMO_BOX.get()));
     v.setItem(1,new net.minecraft.world.item.ItemStack(com.atsuishio.superbwarfare.init.ModItems.RIFLE_AMMO.get(),64));int seats=0,guns=0;
     for(int j=0;j<16;j++)if(v.getSeat(j)!=null){seats++;for(int k=0;k<5;k++)if(v.getGunData(j,k)!=null)guns++;}
     for(String key:h.get()==VvpMod.M.get()?new String[]{"DriverMissile","Rocket"}:new String[]{"Missile"})v.modifyGunData(key,x->x.reloadAmmo(v,false));
     System.out.println("TRIAD SERVER "+h.getId()+" hp="+v.getMaxHealth()+" seats="+seats+" guns="+guns);
    }
   });
  }



  var server=mc.getSingleplayerServer();
  if(tick==100)server.execute(()->server.getPlayerList().getPlayers().getFirst().teleportTo(-11,94,11));
  if(tick<135){mc.player.setYRot(tick<100?180:0);mc.player.setXRot(tick<100?7:34);}
  if(tick>=135 && tick<=310 && (tick-135)%35==0){
   int phase=(tick-135)/35;
   server.execute(()->{var p=server.getPlayerList().getPlayers().getFirst();
    var list=p.serverLevel().getEntitiesOfClass(TriadVehicle.class,new net.minecraft.world.phys.AABB(-20,86,6,20,105,24));list.sort(java.util.Comparator.comparingDouble(x->x.getX()));
    var v=list.get(phase==0?0:phase<=2?phase-1:2);
    if(p.getVehicle()!=v){p.stopRiding();p.startRiding(v,true);}
    v.changeSeat(p,phase==0?9:phase==4?1:0);
    System.out.println("RIDER "+v.getType()+" seat="+v.getSeatIndex(p)+" hide="+v.hidePassenger(p)+" ban="+v.banHand(p));
   });
  }
  if(tick>=135){
   boolean third=tick<170||tick>=240;
   mc.options.setCameraType(third?net.minecraft.client.CameraType.THIRD_PERSON_BACK:net.minecraft.client.CameraType.FIRST_PERSON);
   mc.options.hideGui=third;mc.player.setYRot(tick<170?180:tick<240?210:tick<310?15:90);mc.player.setXRot(tick<170?6:tick<240?2:12);
   if(!third && mc.player.getVehicle() instanceof TriadVehicle v && tick%10==0)
     System.out.println("DIRECTION "+v.getType()+" "+v.getShootDirectionForHud(mc.player,1).distanceTo(v.getShootVec(mc.player,1)));
  }
  if(tick==95||tick==128||tick>=135&&(tick-135)%35==29)
    net.minecraft.client.Screenshot.grab(mc.gameDirectory,mc.getMainRenderTarget(),x->{});
  if(tick==350)mc.stop();
 }
 @SubscribeEvent public static void shown(net.neoforged.neoforge.client.event.RenderPlayerEvent.Post e){
  if(tick%15==0 && e.getEntity().getVehicle() instanceof TriadVehicle v)System.out.println("VISIBLE "+v.getType()+" "+v.getSeatIndex(e.getEntity()));
 }
}
