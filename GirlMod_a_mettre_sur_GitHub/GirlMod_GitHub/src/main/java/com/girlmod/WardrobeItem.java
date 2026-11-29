package com.girlmod;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.world.World;

/** Clic droit = ouvre la garde-robe. */
public class WardrobeItem extends Item {
    public WardrobeItem(Settings settings) { super(settings); }

    @Override
    public ActionResult use(World world, PlayerEntity user, Hand hand) {
        if (user instanceof ServerPlayerEntity sp) Wardrobe.open(sp);
        return ActionResult.SUCCESS;
    }
}
