#include "Live/MuseeLiveRegister.h"
#include "MuseeVision.h"
#include "Components/MeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

void MuseeLive::WriteMaterialRegister(UWorld* World, const FString& OutDir)
{
#if !UE_BUILD_SHIPPING
	FString Wing;
	if (!World || !FParse::Value(FCommandLine::Get(), TEXT("RegisterWing="), Wing) || Wing.IsEmpty()) { return; }
	const FName Tag(*FString::Printf(TEXT("musee.wing:%s"), *Wing));
	using FValues = TArray<TSharedPtr<FJsonValue>>;
	FValues Actors;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* Actor = *It;
		if (!Actor->ActorHasTag(Tag) || Actor->ActorHasTag(TEXT("musee.retired"))) { continue; }
		TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("name"), Actor->GetActorNameOrLabel());
		Row->SetStringField(TEXT("kind"), Actor->GetClass()->GetName());
		Row->SetBoolField(TEXT("hidden"), Actor->IsHidden());
		const FVector P = Actor->GetActorLocation();
		FValues XYZ, Tags, Meshes;
		for (double X : {P.X, P.Y, P.Z}) { XYZ.Add(MakeShared<FJsonValueNumber>(FMath::RoundToDouble(X * 100.0) / 100.0)); }
		for (const FName& T : Actor->Tags) { Tags.Add(MakeShared<FJsonValueString>(T.ToString())); }
		Row->SetArrayField(TEXT("at"), XYZ);
		Row->SetArrayField(TEXT("tags"), Tags);
		TInlineComponentArray<UMeshComponent*> Components(Actor);
		for (UMeshComponent* C : Components)
		{
			const UStaticMeshComponent* S = Cast<UStaticMeshComponent>(C);
			TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
			Entry->SetStringField(TEXT("part"), C->GetName());
			Entry->SetStringField(TEXT("mesh"), S && S->GetStaticMesh() ? S->GetStaticMesh()->GetPathName() : FString());
			Entry->SetBoolField(TEXT("visible"), C->IsVisible() && !C->bHiddenInGame && !Actor->IsHidden());
			FValues Slots;
			for (int32 I = 0; I < C->GetNumMaterials(); ++I)
			{
				const UMaterialInterface* M = C->GetMaterial(I);
				Slots.Add(MakeShared<FJsonValueString>(M ? M->GetPathName() : FString()));
			}
			Entry->SetArrayField(TEXT("materials"), Slots);
			Meshes.Add(MakeShared<FJsonValueObject>(Entry));
		}
		Row->SetArrayField(TEXT("meshes"), Meshes);
		Actors.Add(MakeShared<FJsonValueObject>(Row));
	}
	FString Report;
	if (!FJsonSerializer::Serialize(Actors, TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Report))
		|| !FFileHelper::SaveStringToFile(Report, *(OutDir / TEXT("bindings.json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		UE_LOG(LogMusee, Error, TEXT("Could not write the material register for %s"), *Wing);
		return;
	}
	UE_LOG(LogMusee, Display, TEXT("Material register for %s, %d actors"), *Wing, Actors.Num());
#endif
}
