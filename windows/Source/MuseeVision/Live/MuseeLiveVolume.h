#pragma once

#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"

namespace MuseeLive
{
	// The shot meter controls adaptation speed only. A live look overrides
	// room settings, but must leave the faster meter in charge during a shot.
	inline constexpr float LookPriority = 1000.f;
	inline constexpr float MeterPriority = LookPriority + 1.f;

	inline APostProcessVolume* SpawnOverride(UWorld& World, float Priority)
	{
		// UE 5.8 sorts the volume once, in PostRegisterAllComponents. Even a
		// deferred native actor can register before FinishSpawning.
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		Params.CustomPreSpawnInitialization = [Priority](AActor* Actor)
		{
			APostProcessVolume* Volume = CastChecked<APostProcessVolume>(Actor);
			Volume->bUnbound = true;
			Volume->Priority = Priority;
			Volume->BlendWeight = 1.f;
		};
		return World.SpawnActor<APostProcessVolume>(Params);
	}

	inline bool IsOrdered(const UWorld& World, const APostProcessVolume& Target)
	{
		bool bSeen = false;
		for (IInterface_PostProcessVolume& Other : World.GetPostProcessVolumeIterator())
		{
			const auto P = Other.GetProperties();
			if (P.Settings == &Target.Settings)
			{
				bSeen = true;
			}
			else if (bSeen ? P.Priority <= Target.Priority : P.Priority >= Target.Priority)
			{
				return false;
			}
		}
		return bSeen;
	}
}
