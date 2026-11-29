package com.girlmod;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.world.World;

/** Miroir de poche : clic droit = menu de personnalisation. */
public class MirrorItem extends Item {
    public MirrorItem(Settings settings) { super(settings); }

    @Override
    public ActionResult use(World world, PlayerEntity user, Hand hand) {
        if (user instanceof ServerPlayerEntity sp) CustomizeMenu.open(sp);
        return ActionResult.SUCCESS;
    }
}
