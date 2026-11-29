package com.girlmod;

import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;

/** /garderobe (/wardrobe) et /perso (/customize) */
public final class WardrobeCommand {
    public static void init() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> {
            var wardrobe = dispatcher.register(CommandManager.literal("garderobe").executes(ctx -> {
                Wardrobe.open(ctx.getSource().getPlayerOrThrow());
                return 1;
            }));
            dispatcher.register(CommandManager.literal("wardrobe").redirect(wardrobe));
            var perso = dispatcher.register(CommandManager.literal("perso").executes(ctx -> {
                CustomizeMenu.open(ctx.getSource().getPlayerOrThrow());
                return 1;
            }));
            dispatcher.register(CommandManager.literal("customize").redirect(perso));
        });
    }
}
