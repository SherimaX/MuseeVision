#include "Chenghuai/ChenghuaiStructure.h"

#include "Chenghuai/ChenghuaiGeometry.h"
#include "Chenghuai/ChenghuaiPlan.h"
#include "Chenghuai/ChenghuaiWater.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PostProcessComponent.h"
#include "Components/RectLightComponent.h"
#include "Curves/CurveFloat.h"
#include "Kismet/GameplayStatics.h"
#include "Nature/MuseeNatureActor.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Geometry/MuseeBake.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "MuseeVision.h"
#include "Plan/MuseePlan.h"
#include "ProceduralMeshComponent.h"

/** The actor's side of Chenghuai: components, sections, materials, lights. A named namespace (unity builds). */
namespace ChenghuaiActor
{
	namespace CB = ChenghuaiBuild;

	const TCHAR* PartNames[CB::PartCount] = {
		TEXT("BrickFine"), TEXT("BrickHairline"), TEXT("BrickPointed"), TEXT("PlasterWhite"), TEXT("PlasterRoom"), TEXT("StoneKerb"),
		TEXT("FloorLarge"), TEXT("FloorSmall"), TEXT("CourtPaving"), TEXT("CourtPath"), TEXT("GardenPebble"), TEXT("GardenGround"),
		TEXT("Rockery"), TEXT("PondBed"), TEXT("BlueStone"), TEXT("Granite"), TEXT("StepStone"), TEXT("Engraved"),
		TEXT("RedLacquer"), TEXT("RafterRed"), TEXT("PaintedBeam"), TEXT("GreenLacquer"), TEXT("BlackLacquer"), TEXT("Nanmu"), TEXT("Chestnut"),
		TEXT("Paper"), TEXT("Brass"), TEXT("Plaques"), TEXT("CaseSilk"), TEXT("CaseLamp"), TEXT("LanternSilk"),
		TEXT("Tiles"), TEXT("RoofMortar"), TEXT("Ridges"), TEXT("Glass"), TEXT("Guard"), TEXT("RedPost"), TEXT("NanmuPost"), TEXT("BankStone"), TEXT("Huali"), TEXT("GardenTile")};

#if WITH_EDITOR
	/** Each Aevum corner references the original measured position. Reject
	 * stale stock if the building has changed. Split UV seams before the
	 * existing tangent calculation and keep geometric normals unchanged. */
	static bool ApplyCuts(CB::FChMeshes& Meshes, int32 Id)
	{
		const FString Part = PartNames[Id];
		const FString File = FPaths::ProjectDir() / TEXT("SourceArt/Aevum") / Part / (Part + TEXT(".chuv"));
		if (!FPaths::FileExists(File)) { return true; }
		TArray<uint8> Raw;
		auto& M = Meshes[Id].M;
		constexpr int32 Stride = 5 * sizeof(float);
		if (!FFileHelper::LoadFileToArray(Raw, *File) || Raw.Num() != 4 + Stride * M.Indices.Num() ||
			FMemory::Memcmp(Raw.GetData(), "CH01", 4) != 0) { return false; }
		const bool bColor = !M.Colors.IsEmpty();
		SalonKit::FMeshData Fitted;
		TMap<TPair<int32,FVector2D>, int32> Seams;
		for (int32 i = 0; i < M.Indices.Num(); ++i)
		{
			float Record[5];
			FMemory::Memcpy(Record, Raw.GetData() + 4 + i * Stride, Stride);
			const int32 V = M.Indices[i];
			const FVector Survey(Record[0], Record[1], Record[2]);
			const FVector2D UV(Record[3], Record[4]);
			if (!Survey.Equals(M.Positions[V] * 10.0, 0.025) || UV.ContainsNaN() ||
				UV.X < 0.0 || UV.X > 1.0 || UV.Y < 0.0 || UV.Y > 1.0) { return false; }
			const auto Key = MakeTuple(V, UV);
			int32& To = Seams.FindOrAdd(Key, INDEX_NONE);
			if (To == INDEX_NONE)
			{
				To = Fitted.Positions.Add(M.Positions[V]);
				Fitted.Normals.Add(M.Normals[V]);
				Fitted.UVs.Add(UV);
				if (bColor) { Fitted.Colors.Add(M.Colors.IsValidIndex(V) ? M.Colors[V] : FColor::White); }
			}
			Fitted.Indices.Add(To);
		}
		M = MoveTemp(Fitted);
		UE_LOG(LogMusee, Display, TEXT("Aevum fitted %s, %d triangles"), *Part, M.Indices.Num()/3);
		return true;
	}

	// Workshop survey in millimetres. Read the actual solids before baking,
	// so saw lists stay synchronized with changes to any hall or pier.
	// Optional as-built index for the illustrated guide. One row per
	// nonempty run, retaining the same part and group ids as the cut list.
	// The dimensions are the occupied bounds, not nominal section sizes.
	static bool RecordSchedule(const CB::FChMeshes& Meshes)
	{
		FString Rows(TEXT("part\tgroup\tassembly\titem\tclosed\ttriangles\tx0\ty0\tz0\tx1\ty1\tz1\n"));
		for (int32 Id = 0; Id < CB::PartCount; ++Id)
		{
			const auto& Part = Meshes[Id];
			const auto& Mesh = Part.M;
			for (int32 G = 0; G < Part.Groups.Num(); ++G)
			{
				const auto& Group = Part.Groups[G];
				const int32 End = Part.Groups.IsValidIndex(G+1) ? Part.Groups[G+1].FirstIndex : Mesh.Indices.Num();
				if (End <= Group.FirstIndex) { continue; }
				FBox Box(ForceInit);
				for (int32 I = Group.FirstIndex; I < End; ++I)
				{
					Box += Mesh.Positions[Mesh.Indices[I]] * 10.;
				}
				auto Safe = [](const FString& S)
				{
					return S.Replace(TEXT("\t"), TEXT(" ")).Replace(TEXT("\r"), TEXT(" ")).Replace(TEXT("\n"), TEXT(" "));
				};
				Rows += FString::Printf(TEXT("%s\t%d\t%s\t%s\t%d\t%d\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\n"),
					PartNames[Id], G, *Safe(Group.Assembly), *Safe(Group.Name), Group.bClosed ? 1 : 0, (End-Group.FirstIndex)/3,
					Box.Min.X, Box.Min.Y, Box.Min.Z, Box.Max.X, Box.Max.Y, Box.Max.Z);
			}
		}
		const FString Path = FPaths::ProjectSavedDir() / TEXT("Chenghuai.schedule.tsv");
		return FFileHelper::SaveStringToFile(Rows, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	static bool RecordStock(const CB::FChMeshes& Meshes)
	{
		const bool bGuide = FPlatformMisc::GetEnvironmentVariable(TEXT("CH_BUILD_GUIDE")) == TEXT("1");
		if (bGuide && !RecordSchedule(Meshes))
		{
			return false;
		}
		FString Survey(TEXT("# Chenghuai cut survey 1 | millimetres | triangle vertex order\n"));
		FString Joints;
		for (int32 Id : {CB::StepStone, CB::Granite, CB::BankStone, CB::StoneKerb, CB::BlueStone, CB::FloorLarge, CB::FloorSmall, CB::GardenTile, CB::RedPost, CB::NanmuPost, CB::Huali, CB::RedLacquer, CB::Chestnut, CB::Nanmu})
		{
			const bool bJoinery = Id == CB::RedLacquer || Id == CB::Chestnut || Id == CB::Nanmu;
			if (bJoinery && !bGuide) { continue; }
			FString& Target = bJoinery ? Joints : Survey;
			const auto& Part = Meshes[Id];
			const auto& M = Part.M;
			for (int32 g = 0; g < Part.Groups.Num(); ++g)
			{
				const int32 First = Part.Groups[g].FirstIndex;
				const int32 End = g + 1 < Part.Groups.Num() ? Part.Groups[g + 1].FirstIndex : M.Indices.Num();
				if (End == First) { continue; }
				const FString& Name = Part.Groups[g].Name;
				if (bJoinery && !(Name == TEXT("Column") || Name == TEXT("Frame post") ||
					Name == TEXT("Screen post") || Name.StartsWith(TEXT("Door ")))) { continue; }
				Target += FString::Printf(TEXT("piece|%s|%d|%s|%d\n"), PartNames[Id], g, *Part.Groups[g].Name, End - First);
				for (int32 i = First; i < End; ++i)
				{
					const int32 V = M.Indices[i];
					const FVector P = M.Positions[V] * 10.0;
					const FVector N = M.Normals[V];
					Target += FString::Printf(TEXT("%.4f %.4f %.4f %.6f %.6f %.6f\n"), P.X, P.Y, P.Z, N.X, N.Y, N.Z);
				}
			}
		}
		if (bGuide && !FFileHelper::SaveStringToFile(Joints, *(FPaths::ProjectSavedDir() / TEXT("Chenghuai.joints")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
		{
			return false;
		}
		const FString Path = FPaths::ProjectSavedDir() / TEXT("Chenghuai.stock");
		const bool bDone = FFileHelper::SaveStringToFile(Survey, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		UE_LOG(LogMusee, Display, TEXT("Survey %s (%d characters)"), *Path, Survey.Len());
		return bDone;
	}
#endif

	enum class EGroup : uint8 { Structure, Paving, GardenStone, Frame, Roof, Glass, Guard };

	EGroup ComponentOf(int32 Part)
	{
		if (Part == CB::FloorLarge || Part == CB::FloorSmall) { return EGroup::Paving; }
		// The terrace, bank and path edges change together. The heavy rockery can stay baked.
		if (Part == CB::Granite || Part == CB::BankStone || Part == CB::BlueStone || Part == CB::PondBed ||
			Part == CB::GardenGround || Part == CB::GardenPebble || Part == CB::GardenTile) { return EGroup::GardenStone; }
		if (Part <= CB::Engraved) { return EGroup::Structure; }
		if (Part <= CB::LanternSilk || Part == CB::RedPost || Part == CB::NanmuPost || Part == CB::Huali) { return EGroup::Frame; }
		if (Part <= CB::Ridges) { return EGroup::Roof; }
		if (Part == CB::Glass) { return EGroup::Glass; }
		return EGroup::Guard;
	}

	/** Its section index in that component. */
	int32 SectionOf(int32 Part)
	{
		const EGroup C = ComponentOf(Part);
		int32 First = 0;
		for (int32 p = 0; p < Part; ++p) { if (ComponentOf(p) == C) { ++First; } }
		return First;
	}

	TSoftObjectPtr<UMaterialInterface> Soft(const FString& Path)
	{
		return TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(Path));
	}

	FString MaterialPath(const TCHAR* Folder, const TCHAR* Name) { return FString::Printf(TEXT("%s/%s.%s"), Folder, Name, Name); }

	// Hard normals must meet on the original arris after Nanite displacement.
	// On a planar face, distances to its supporting lines interpolate exactly.
	// Carry one per colour channel (byte units of 2 cm, up to 5.10 m).
	// Only the dedicated brick master consumes this payload. UVs and cut
	// normals remain available for the surface and the lighting.
	static void BrickArrises(SalonKit::FMeshData& M, const TCHAR* Part)
	{
		check(M.Colors.IsEmpty());
		const auto& P = M.Positions;   // cm
		const auto& I = M.Indices;
		TArray<int32> Uses;
		Uses.AddZeroed(P.Num());
		for (const int32 Index : I) { ++Uses[Index]; }
		// Unclassified caps and shared profiles stay on the cut surface.
		M.Colors.Init(FColor(0, 0, 0, 0), P.Num());
		int32 Faces = 0;
		double Protected = 0.0, Total = 0.0;
		auto Area = [&](int32 K)
		{
			return 0.5 * FVector::CrossProduct(P[I[K+1]] - P[I[K]], P[I[K+2]] - P[I[K]]).Size();
		};
		for (int32 K = 0; K < I.Num(); K += 3) { Total += Area(K); }
		for (int32 K = 0; K + 5 < I.Num(); K += 3)
		{
			// FMeshData emits a private A-B-C-D ring for both Rect and
			// Quad. Tri may reverse the two windings independently.
			const int32 A = I[K];
			if (I[K+3] != A || A+3 >= P.Num() || Uses[A] != 2 || Uses[A+1] != 1 ||
				Uses[A+2] != 2 || Uses[A+3] != 1) { continue; }
			if (FMath::Min(I[K+1], I[K+2]) != A+1 || FMath::Max(I[K+1], I[K+2]) != A+2 ||
				FMath::Min(I[K+4], I[K+5]) != A+2 || FMath::Max(I[K+4], I[K+5]) != A+3) { continue; }

			auto Distance = [&](int32 Vertex, int32 Edge) -> uint8
			{
				const int32 Next = (Edge + 1) % 4;
				if (Vertex == Edge || Vertex == Next) { return 0; }
				const FVector Start = P[A+Edge];
				const FVector Along = (P[A+Next] - Start).GetSafeNormal();
				const double D = FVector::CrossProduct(Along, P[A+Vertex] - Start).Size();
				return uint8(FMath::Clamp(FMath::RoundToInt(D * 0.5), 0, 255));
			};
			for (int32 J = 0; J < 4; ++J)
			{
				M.Colors[A+J] = FColor(Distance(J,0), Distance(J,1), Distance(J,2), Distance(J,3));
			}
			++Faces;
			Protected += Area(K) + Area(K + 3);
			K += 3;
		}
		UE_LOG(LogMusee, Display, TEXT("Brick arrises %s: %d faces, %.2f of %.2f m2 retain relief"),
			Part, Faces, Protected * 0.0001, Total * 0.0001);
	}

	void WriteObj(const CB::FChMeshes& M, FString& Out)
	{
		Out = TEXT("# AChenghuaiStructure geometry: centimetres, x east, y south, z up. Groups: part|assembly|solid|closed.\n");
		int32 Offset = 1;
		for (int32 p = 0; p < CB::PartCount; ++p)
		{
			const SalonKit::FMeshData& D = M[p].M;
			Out += FString::Printf(TEXT("o %s\n"), PartNames[p]);
			for (int32 i = 0; i < D.Positions.Num(); ++i)
			{
				const FVector& P = D.Positions[i];
				const FVector& N = D.Normals[i];
				Out += FString::Printf(TEXT("v %.4f %.4f %.4f\nvn %.4f %.4f %.4f\nvt %.4f %.4f\n"), P.X, P.Y, P.Z, N.X, N.Y, N.Z, D.UVs[i].X, D.UVs[i].Y);
			}
			const TArray<ChenghuaiKit::FGroup>& Groups = M[p].Groups;
			for (int32 g = 0; g < Groups.Num(); ++g)
			{
				const int32 First = Groups[g].FirstIndex;
				const int32 End = g + 1 < Groups.Num() ? Groups[g + 1].FirstIndex : D.Indices.Num();
				Out += FString::Printf(TEXT("g %s|%s|%s|%d\n"), PartNames[p], *Groups[g].Assembly, *Groups[g].Name, Groups[g].bClosed ? 1 : 0);
				for (int32 t = First; t + 2 < End; t += 3)
				{
					const int32 A = D.Indices[t] + Offset, B = D.Indices[t + 1] + Offset, C = D.Indices[t + 2] + Offset;
					Out += FString::Printf(TEXT("f %d/%d/%d %d/%d/%d %d/%d/%d\n"), A, A, A, B, B, B, C, C, C);
				}
			}
			Offset += D.Positions.Num();
		}
	}

	void WriteObjCommand(const TArray<FString>& Args)
	{
		const FString Path = Args.Num() > 0 ? Args[0] : FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Chenghuai"), TEXT("Chenghuai.obj"));
		const bool bOk = AChenghuaiStructure::WriteGeometryObj(Path);
		UE_LOG(LogMusee, Log, TEXT("Chenghuai geometry %s %s."), bOk ? TEXT("written to") : TEXT("NOT written to"), *Path);
	}

	FAutoConsoleCommand GWriteObjCommand(
		TEXT("musee.Chenghuai.WriteObj"),
		TEXT("Writes Chenghuai's geometry as OBJ (default Saved/Chenghuai/Chenghuai.obj) for the checks."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&WriteObjCommand));

	/** musee.Chenghuai.Stats: triangles per part. */
	void StatsCommand(const TArray<FString>& Args)
	{
		const CB::FChMeshes M = CB::BuildMeshes();
		int32 Total = 0;
		for (int32 p = 0; p < CB::PartCount; ++p)
		{
			const int32 T = M[p].M.Indices.Num() / 3;
			Total += T;
			UE_LOG(LogMusee, Log, TEXT("Chenghuai %-14s %8d triangles, %6d solids"), PartNames[p], T, M[p].Groups.Num());
		}
		UE_LOG(LogMusee, Log, TEXT("Chenghuai total %d triangles"), Total);
	}

	/** musee.Chenghuai.Preview: for a test run, places the wing at the origin (not saved) and hides the Sculpture Hall. */
	void Preview(const TArray<FString>& Args, UWorld* World)
	{
		if (!World) { return; }
		AChenghuaiStructure* Wing = nullptr;
		for (TActorIterator<AChenghuaiStructure> It(World); It; ++It) { Wing = *It; break; }
		if (!Wing)
		{
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			Wing = World->SpawnActor<AChenghuaiStructure>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
		}
		int32 Hidden = 0;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			const FString Cls = It->GetClass()->GetName();
			bool bSculpture = Cls == TEXT("SculptureHallStructure");
			for (const FName& Tag : It->Tags)
			{
				const FString T = Tag.ToString();
				if (T == TEXT("musee.wing:SculptureHall") || T.StartsWith(TEXT("prim:/Museum/SculptureHall"))) { bSculpture = true; }
			}
			if (bSculpture)
			{
				It->SetActorHiddenInGame(true);
				It->SetActorEnableCollision(false);
				++Hidden;
			}
		}
		UE_LOG(LogMusee, Log, TEXT("Chenghuai preview: native wing %s, %d Sculpture Hall actors hidden."), Wing ? TEXT("placed") : TEXT("NOT placed"), Hidden);
	}

	FAutoConsoleCommandWithWorldAndArgs GPreviewCommand(
		TEXT("musee.Chenghuai.Preview"),
		TEXT("Places Chenghuai at the origin for this run (not saved) and hides the Sculpture Hall."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Preview));

	FAutoConsoleCommand GStatsCommand(TEXT("musee.Chenghuai.Stats"), TEXT("Chenghuai's triangles per part."),
									  FConsoleCommandWithArgsDelegate::CreateStatic(&StatsCommand));
}

namespace CHA = ChenghuaiActor;

AChenghuaiStructure::AChenghuaiStructure()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.5f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	auto Make = [this](const TCHAR* ComponentName, bool bCollision)
	{
		UProceduralMeshComponent* Component = CreateDefaultSubobject<UProceduralMeshComponent>(ComponentName);
		Component->SetupAttachment(RootComponent);
		Component->bUseAsyncCooking = true;
		if (bCollision)
		{
			Component->bUseComplexAsSimpleCollision = true;
			Component->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
			Component->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		}
		else
		{
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		return Component;
	};
	Structure = Make(TEXT("Structure"), true);
	Paving = Make(TEXT("Paving"), true);
	GardenStone = Make(TEXT("GardenStone"), true);
	Frame = Make(TEXT("Frame"), true);
	Roof = Make(TEXT("Roof"), false);
	Glass = Make(TEXT("Glass"), false);
	Glass->SetCastShadow(false);
	Water = Make(TEXT("Water"), false);
	Water->SetCastShadow(false);
	MuseeBake::NoBake(Water);   // Single Layer Water can't be Nanite
	Guard = Make(TEXT("Guard"), true);
	Guard->SetVisibility(false);
	Guard->SetHiddenInGame(true);
	Guard->SetCastShadow(false);
	Guard->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	MuseeBake::NoBake(Guard);

	// Outdoors in the courts and the garden: the grounds' exposure curve (AMuseeLandscape's), blended in by Tick.
	CourtExposureCurve = CreateDefaultSubobject<UCurveFloat>(TEXT("CourtExposureCurve"));
	// (A sunlit court of grey brick and white lime meters EV100 14-15: exposed as a photographer would, the lime just
	// short of clipping and the paving mid-grey, about a stop under the grounds' curve, which is set for lawn.)
	// (2026-09-26: a stop lower in sun: sunlit grey brick reads mid-grey (sRGB ~125-140), the lime just off white, as
	// Gongwangfu's courts do in the reference photographs; the night keys expose a lantern-lit court as a night
	// photograph would, the paving in the lanterns' pools legible, the moonlit roofs dim.)
	for (const FVector2f Key : {FVector2f(-4.f, -1.1f), FVector2f(-1.f, -0.8f), FVector2f(3.f, 0.0f), FVector2f(6.f, 0.4f), FVector2f(11.5f, 0.1f), FVector2f(12.5f, -0.2f),
								FVector2f(13.5f, -0.7f), FVector2f(14.5f, -1.1f), FVector2f(15.5f, -1.3f), FVector2f(17.f, -1.4f)})
	{
		CourtExposureCurve->FloatCurve.AddKey(Key.X, Key.Y);
	}
	CourtExposure = CreateDefaultSubobject<UPostProcessComponent>(TEXT("CourtExposure"));
	CourtExposure->SetupAttachment(RootComponent);
	CourtExposure->bUnbound = true;
	CourtExposure->Priority = 6.f;   // over the grounds' (5, whose trace doesn't find this wing), under the wings' zones (10)
	CourtExposure->BlendWeight = 0.f;
	CourtExposure->Settings.bOverride_AutoExposureBias = true;
	CourtExposure->Settings.AutoExposureBias = 0.f;
	CourtExposure->Settings.bOverride_AutoExposureBiasCurve = true;
	CourtExposure->Settings.AutoExposureBiasCurve = CourtExposureCurve;
	// At night the museum's floor (EV100 5.5: a lamplit gallery) would leave a court lit by lanterns and the moon black;
	// out here the eye (and a photographer) adapts further.
	CourtExposure->Settings.bOverride_AutoExposureMinBrightness = true;
	CourtExposure->Settings.AutoExposureMinBrightness = -3.0f;   // a full moon's court meters about EV100 -2 to -3: a night photograph's exposure
	// (the museum's histogram starts at EV100 0, which pinned a moonlit court's metering there: 3 stops under)
	CourtExposure->Settings.bOverride_HistogramLogMin = true;
	CourtExposure->Settings.HistogramLogMin = -8.f;
	// (Round 11: under the museum's 6600 K white the courts were a yellow cast: the lime walls cream, the grey brick and
	// the Taihu stone ochre, the leaves lime. A photographer in the sun balances near daylight: 5700 K here clears the
	// lime to white and the stone to grey (the approved views), and a tenth off the saturation takes the game look off
	// the greens and the reds. This wing's own volume only: the other rooms keep the museum's grade.)
	CourtExposure->Settings.bOverride_WhiteTemp = true;
	CourtExposure->Settings.WhiteTemp = 5700.f;
	CourtExposure->Settings.bOverride_ColorSaturation = true;
	CourtExposure->Settings.ColorSaturation = FVector4(0.9, 0.9, 0.9, 1.0);
	// (Round 6: the references' tones: the same highlights, but mid-tones and shade a good deal darker (median 66-97 of
	// 255 to our 120-137): deep shade under the eaves and in the galleries, not open-sky fill. A gamma under 1 on this
	// wing's own volumes only (no global cvar), a breath more contrast; the sunlit lime and sky stay where they were.)
	RoomExposure = CreateDefaultSubobject<UPostProcessComponent>(TEXT("RoomExposure"));
	RoomExposure->SetupAttachment(RootComponent);
	RoomExposure->bUnbound = true;
	RoomExposure->Priority = 6.f;
	RoomExposure->BlendWeight = 0.f;
	RoomExposure->Settings.bOverride_AutoExposureBias = true;
	RoomExposure->Settings.AutoExposureBias = 0.9f - 0.7f;   // the museum's 0.9 (setup_project.EXPOSURE_BIAS) less 0.7 stop
	// The rooms' own white: daylight through old paper (about 5000 K) and the cases' 3500 K lamps, balanced as a
	// photographer would in them (the museum's 6600 K left them peach under the red timber).
	RoomExposure->Settings.bOverride_WhiteTemp = true;
	RoomExposure->Settings.WhiteTemp = 5300.f;
	for (UPostProcessComponent* PP : {CourtExposure.Get(), RoomExposure.Get()})
	{
		PP->Settings.bOverride_ColorGamma = true;
		PP->Settings.ColorGamma = FVector4(0.8, 0.8, 0.8, 1.0);
		PP->Settings.bOverride_ColorContrast = true;
		PP->Settings.ColorContrast = FVector4(1.06, 1.06, 1.06, 1.0);
		// (Round 7: the toe lifted a little, the 10th percentile 20 -> about 30 of 255 as the references', the mid-tones
		// kept dark.)
		PP->Settings.bOverride_ColorGammaShadows = true;
		PP->Settings.ColorGammaShadows = FVector4(1.14, 1.14, 1.14, 1.0);
	}

	const TArray<ChenghuaiBuild::FChLight> L = ChenghuaiBuild::Lights();
	for (int32 i = 0; i < L.Num(); ++i)
	{
		URectLightComponent* Light = CreateDefaultSubobject<URectLightComponent>(*FString::Printf(TEXT("Lamp%03d"), i));
		Light->SetupAttachment(RootComponent);
		Light->SetMobility(EComponentMobility::Movable);
		Lamps.Add(Light);
	}

	const TCHAR* Folder = TEXT("/Game/Museum/Materials/Chenghuai");
	const TCHAR* Materials = TEXT("/Game/Museum/Materials");
	const TCHAR* Usd = TEXT("/Game/Museum/Materials/USD");
	for (int32 p = 0; p < ChenghuaiBuild::PartCount; ++p)
	{
		PartMaterials.Add(CHA::Soft(CHA::MaterialPath(Folder, *FString::Printf(TEXT("MI_Ch_%s"), CHA::PartNames[p]))));
	}
	// Until Scripts/chenghuai.py has made them: the museum's own nearest materials.
	const FString Stone = CHA::MaterialPath(Usd, TEXT("MI_stone_grey")), Plaster = CHA::MaterialPath(Materials, TEXT("M_Plaster"));
	const FString Timber = CHA::MaterialPath(Usd, TEXT("MI_timber_dark_r70")), Tile = CHA::MaterialPath(Usd, TEXT("MI_roof_tiles"));
	const FString Coping = CHA::MaterialPath(Usd, TEXT("MI_roof_coping")), Glass0 = CHA::MaterialPath(Materials, TEXT("M_Glass"));
	for (int32 p = 0; p < ChenghuaiBuild::PartCount; ++p)
	{
		FString F = Stone;
		if (p == ChenghuaiBuild::PlasterWhite || p == ChenghuaiBuild::PlasterRoom || p == ChenghuaiBuild::Paper) { F = Plaster; }
		else if (CHA::ComponentOf(p) == CHA::EGroup::Frame) { F = Timber; }
		else if (p == ChenghuaiBuild::Tiles) { F = Tile; }
		else if (p == ChenghuaiBuild::RoofMortar || p == ChenghuaiBuild::Ridges) { F = Coping; }
		else if (p == ChenghuaiBuild::Glass) { F = Glass0; }
		Fallbacks.Add(CHA::Soft(F));
	}
	WaterMaterial = CHA::Soft(CHA::MaterialPath(Folder, TEXT("MI_Ch_Pond")));   // (Scripts/chenghuai.py: a still, green-brown Suzhou pond)
	DaylightParameters = TSoftObjectPtr<UMaterialParameterCollection>(FSoftObjectPath(TEXT("/Game/Museum/Materials/MPC_Musee.MPC_Musee")));

	AddTags();
	PlaceLights();
}

TArray<FString> AChenghuaiStructure::GetReplacedImportPrims()
{
	// The Sculpture Hall's imported pieces (its court, passage, laylight, bench, plinths and the retired scans).
	return {TEXT("/Museum/SculptureHall")};
}

TArray<FString> AChenghuaiStructure::GetPartNames()
{
	TArray<FString> Out;
	for (int32 p = 0; p < ChenghuaiBuild::PartCount; ++p) { Out.Add(CHA::PartNames[p]); }
	return Out;
}

TArray<FVector2D> AChenghuaiStructure::GetPondOutline()
{
	const TArray<FVector2D> Edge = ChenghuaiWater::PondOutline();
	FVector2D C = FVector2D::ZeroVector;
	for (const FVector2D& P : Edge) { C += P; }
	C /= FMath::Max(1, Edge.Num());
	TArray<FVector2D> Out;
	for (const FVector2D& P : Edge) { Out.Add(P + (C - P).GetSafeNormal() * 0.12); }
	return Out;
}

bool AChenghuaiStructure::WriteCutSurvey()
{
#if WITH_EDITOR
	return CHA::RecordStock(ChenghuaiBuild::BuildMeshes());
#else
	return false;
#endif
}

bool AChenghuaiStructure::RefreshVisitorGuard()
{
#if WITH_EDITOR
	if (!IsRunningCommandlet() || !Guard || !MuseeBake::IsBaked(this)) { return false; }
	// A selected static mesh bake must never save its temporary level.
	// Rebuild this component independently on a fresh load of the baked map.
	const ChenghuaiBuild::FChMeshes Meshes = ChenghuaiBuild::BuildMeshes();
	const auto& Stops = Meshes[ChenghuaiBuild::Guard].M;
	if (Stops.Indices.IsEmpty()) { return false; }
	Guard->Modify();
	Stops.Write(Guard, CHA::SectionOf(ChenghuaiBuild::Guard), true);
	return Guard->GetNumSections() > 0;
#else
	return false;
#endif
}

bool AChenghuaiStructure::WriteGeometryObj(const FString& Path)
{
	const ChenghuaiBuild::FChMeshes Meshes = ChenghuaiBuild::BuildMeshes();
	FString Text;
	CHA::WriteObj(Meshes, Text);
	return FFileHelper::SaveStringToFile(Text, *Path);
}

void AChenghuaiStructure::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Build();
	ApplyMaterials();
	PlaceLights();
	AddTags();
}

void AChenghuaiStructure::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	PlaceLights();
	AddTags();
}

void AChenghuaiStructure::BeginPlay()
{
	Super::BeginPlay();
	Build();
	ApplyMaterials();
	LastDaylight = -1.f;
}

void AChenghuaiStructure::EndPlay(const EEndPlayReason::Type Reason)
{
	SetHallReconstruction(false);
	Super::EndPlay(Reason);
}

void AChenghuaiStructure::SetHallReconstruction(bool bNear)
{
	if (bNear == bInHallRange) { return; }
	bInHallRange = bNear;
	// UE 5.8 + the bundled DLSS plugin. The default F model left moving
	// black squares on rubbed surfaces. D keeps the reflected doorway.
	// This selects a model only. Never force DLSS, RR, or a screen scale.
	IConsoleVariable* Preset = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSSRR.Preset"));
	if (!Preset) { return; }
	static const FName Tag(TEXT("Musee.Chenghuai.Hall"));
	constexpr int32 ModelD = 4;
	if (bNear)
	{
		// Use a tagged, removable setting below game and user config.
		// Leave any pre-existing choice, including an explicit 0, alone.
		if (Preset->TestFlags(ECVF_SetByMask) || Preset->GetInt() != 0) { return; }
		Preset->Set(ModelD, ECVF_SetByScalability, Tag);
		bOwnHallPreset = true;
	}
	else
	{
		if (!bOwnHallPreset) { return; }
		bOwnHallPreset = false;
		Preset->Unset(ECVF_SetByScalability, Tag);
	}
	UE_LOG(LogMusee, Log, TEXT("Chenghuai hall RR %s, preset %d."), bNear ? TEXT("entered") : TEXT("left"), Preset->GetInt());
}

void AChenghuaiStructure::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* World = GetWorld();
	if (!World || !World->IsGameWorld()) { return; }
	float Daylight = 0.f;
	if (UMaterialParameterCollection* Collection = DaylightParameters.LoadSynchronous())
	{
		Daylight = UKismetMaterialLibrary::GetScalarParameterValue(this, Collection, TEXT("Daylight"));
	}
	if (FMath::Abs(Daylight - LastDaylight) > 0.01f) { UpdateLights(Daylight); }
	UpdateCourtExposure(DeltaSeconds);
}

void AChenghuaiStructure::UpdateCourtExposure(float DeltaSeconds)
{
	if (!CourtExposure) { return; }
	float Target = 0.f, RoomTarget = 0.f;
	bool bGardenShade = false;
	UWorld* World = GetWorld();
	APlayerCameraManager* Camera = World ? UGameplayStatics::GetPlayerCameraManager(this, 0) : nullptr;
	bool bInRange = false;
	if (Camera)
	{
		const FVector At = Camera->GetCameraLocation();
		const FVector Plan = At / MuseePlan::Cm;   // this actor stands at the origin in plan metres (x east, y south)
		// The site, and the open porch from the Rotunda's north door to the gate (a court too, under the sky).
		const bool bOnSite = (Plan.X > Chenghuai::SiteW && Plan.X < Chenghuai::SiteE && Plan.Y > Chenghuai::SiteN && Plan.Y < Chenghuai::SiteS - 0.3)
			|| (FMath::Abs(Plan.X) < Chenghuai::PorchWallOut && Plan.Y < -Chenghuai::DrumOuter - 0.3 && Plan.Y >= Chenghuai::SiteS - 0.3);
		// Indoors are the rooms (their plan rectangles inside the walls); the courts, the garden and the open structures
		// in them (the gate, the verandas and galleries, the walk, the pavilions) are outdoors, as a photographer would
		// expose there. (A roof trace alone put the walk and the pavilions indoors.)
		const double X = Plan.X, Y = Plan.Y;
		auto In = [X, Y](double X0, double X1, double Y0, double Y1) { return X > X0 && X < X1 && Y > Y0 && Y < Y1; };
		const double M = 2.0 * Chenghuai::Axis;   // the east side's mirror
		// Reading a large fitted atlas from its smallest mips mixes
		// unrelated faces. Request this floor as the visitor crosses the
		// inner court. Release it to normal streaming after the approach.
		// A metre of hysteresis avoids repeated transitions at the edge.
		const double Margin = bInHallRange ? 1. : 0.;
		const bool bNearHall = bOnSite && Plan.Z > -1.5
			&& In(Chenghuai::EarX0 - 3. - Margin, M - Chenghuai::EarX0 + 3. + Margin,
				Chenghuai::HallBack - 3. - Margin, Chenghuai::HallFace + 11. + Margin);
		// Leave PIE, network play and shared viewports alone.
		bInRange = bNearHall && World->WorldType == EWorldType::Game
			&& World->GetNetMode() == NM_Standalone && World->GetNumPlayerControllers() == 1;
		if (bNearHall && !bFloorRequested && PartMaterials.IsValidIndex(ChenghuaiBuild::FloorLarge))
		{
			if (UMaterialInterface* Floor = PartMaterials[ChenghuaiBuild::FloorLarge].Get())
			{
				Floor->SetForceMipLevelsToBeResident(false, false, 10.f);
				bFloorRequested = true;
			}
		}
		if (!bNearHall) { bFloorRequested = false; }
		const bool bFlowerHall = In(Chenghuai::FlowerHallX0, Chenghuai::FlowerHallX1, Chenghuai::FlowerHallN, Chenghuai::FlowerHallS);
		const bool bRoom = In(Chenghuai::InW, Chenghuai::FrontRowX1, Chenghuai::FrontRowFace, Chenghuai::InS)
			|| In(Chenghuai::InW, Chenghuai::SideHallFace, Chenghuai::SideHallN, Chenghuai::SideHallS)
			|| In(M - Chenghuai::SideHallFace, M - Chenghuai::InW, Chenghuai::SideHallN, Chenghuai::SideHallS)
			|| In(Chenghuai::HallX0, Chenghuai::HallX1, Chenghuai::HallBack, Chenghuai::HallFace)
			|| In(Chenghuai::EarX0, Chenghuai::EarX1, Chenghuai::EarN, Chenghuai::EarS)
			|| In(M - Chenghuai::EarX1, M - Chenghuai::EarX0, Chenghuai::EarN, Chenghuai::EarS)
			|| In(Chenghuai::InW, Chenghuai::HouseInE, Chenghuai::InN, Chenghuai::RearRowFace)
			|| bFlowerHall;
		// A cold entry can spend several seconds sampling different cuts
		// in one coarse mip. Give the nearby side rooms one finite request.
		// Do not hold other wings' textures or pin the atlases permanently.
		const bool bSide = bOnSite && Plan.Z > -1.5 && !bNearHall && bRoom;
		if (bSide && !bSideRequested)
		{
			for (int32 Id : {ChenghuaiBuild::BrickFine, ChenghuaiBuild::FloorSmall, ChenghuaiBuild::RedPost})
			{
				if (UMaterialInterface* Facing = PartMaterials.IsValidIndex(Id) ? PartMaterials[Id].Get() : nullptr)
				{
					Facing->SetForceMipLevelsToBeResident(false, false, 12.f);
				}
			}
		}
		bSideRequested = bSide;
		RoomTarget = bOnSite && bRoom && Plan.Z > -1.5 ? 1.f : 0.f;
		bGardenShade = bFlowerHall && RoomTarget > 0.f;
		if (bOnSite && !bRoom && Plan.Z > -1.5)
		{
			FCollisionQueryParams Params(SCENE_QUERY_STAT(ChenghuaiOutdoors), false);
			Params.AddIgnoredActor(Camera->GetViewTarget());
			FHitResult Down;
			const bool bOnWing = World->LineTraceSingleByChannel(Down, At, At - FVector(0.0, 0.0, 1000.0), ECC_Visibility, Params) && Down.GetActor() == this;
			Target = bOnWing ? 1.f : 0.f;
		}
	}
	SetHallReconstruction(bInRange);
	if ((Target > 0.5f) != bWasOutdoor)
	{
		bWasOutdoor = Target > 0.5f;
		UE_LOG(LogMusee, Log, TEXT("Chenghuai: the courts' exposure %s."), bWasOutdoor ? TEXT("on (open sky)") : TEXT("off"));
	}
	OutdoorWeight = FMath::FInterpConstantTo(OutdoorWeight, Target, DeltaSeconds, 1.5f);
	CourtExposure->BlendWeight = OutdoorWeight;
	RoomWeight = FMath::FInterpConstantTo(RoomWeight, RoomTarget, DeltaSeconds, 1.5f);
	if (RoomExposure)
	{
		// By day the rooms are hushed under their paper windows; after dark they are lamplit galleries (the cases the
		// light), metered as the museum's rooms at night are.
		const float Day = FMath::Clamp((LastDaylight - 0.05f) / 0.3f, 0.f, 1.f);
		RoomExposure->Settings.AutoExposureBias = 0.9f + RoomExposureStops * Day;
		// Linquan has an open southern bay facing the sky. Allow the camera
		// to adapt to shade at the same rate as it crosses the threshold.
		const float Kelvin = FMath::Lerp(5300.f, 6500.f, bGardenShade ? Day : 0.f);
		float& White = RoomExposure->Settings.WhiteTemp;
		White = FMath::FInterpConstantTo(White, Kelvin, DeltaSeconds, 3300.f);
		RoomExposure->BlendWeight = RoomWeight;
	}
}

void AChenghuaiStructure::AddTags()
{
	Tags.AddUnique(FName(TEXT("musee.building")));
	Tags.AddUnique(FName(TEXT("musee.wing:Chenghuai")));
	Tags.AddUnique(MuseeBake::BakeableTag());
}

void AChenghuaiStructure::Build()
{
	if (MuseeBake::IsBaked(this)) { return; }
	BuildProcedural();
}

double AChenghuaiStructure::RebuildLive()
{
	const double T0 = FPlatformTime::Seconds();
	if (MuseeBake::IsBaked(this))
	{
		// the bake's static meshes stand down; the procedural components it retired come back as they were
		// (MuseeBakeLibrary's Retire keeps their visibility and collision in a musee.bake.was:<visible>,<collision> tag)
		for (UActorComponent* C : GetComponents())
		{
			if (!C) { continue; }
			if (UPrimitiveComponent* P = Cast<UPrimitiveComponent>(C); P && C->ComponentTags.Contains(MuseeBake::BakedTag()))
			{
				P->SetVisibility(false);
				P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				continue;
			}
			if (UProceduralMeshComponent* Proc = Cast<UProceduralMeshComponent>(C))
			{
				for (const FName& Tag : Proc->ComponentTags)
				{
					FString Visible, Collision;
					if (!Tag.ToString().StartsWith(TEXT("musee.bake.was:")) || !Tag.ToString().RightChop(15).Split(TEXT(","), &Visible, &Collision)) { continue; }
					Proc->SetVisibility(Visible != TEXT("0"));
					Proc->SetCollisionEnabled(static_cast<ECollisionEnabled::Type>(FCString::Atoi(*Collision)));
				}
			}
		}
	}
	BuildProcedural();
	ApplyMaterials();
	return (FPlatformTime::Seconds() - T0) * 1000.0;
}

UProceduralMeshComponent* AChenghuaiStructure::PartComponent(int32 Part) const
{
	switch (CHA::ComponentOf(Part))
	{
	case CHA::EGroup::Structure: return Structure.Get();
	case CHA::EGroup::Paving: return Paving.Get();
	case CHA::EGroup::GardenStone: return GardenStone.Get();
	case CHA::EGroup::Frame: return Frame.Get();
	case CHA::EGroup::Roof: return Roof.Get();
	case CHA::EGroup::Glass: return Glass.Get();
	case CHA::EGroup::Guard: return Guard.Get();
	}
	checkNoEntry();
	return nullptr;
}

void AChenghuaiStructure::BuildProcedural()
{
	ChenghuaiBuild::FChMeshes Meshes = ChenghuaiBuild::BuildMeshes();
	// A selective mesh round tags the other render groups just for
	// the commandlet. Keep the shared layout, but avoid creating those
	// sections and cooking their collision. Water and guards normally
	// carry NoBake even in a complete build and must stay procedural.
	const auto Needed = [this](UProceduralMeshComponent* Group)
	{
		if (!Group) { return false; }
		if (Group == Water || Group == Guard) { return true; }
#if WITH_EDITOR
		if (IsRunningCommandlet() && Group->ComponentHasTag(MuseeBake::NoBakeTag())) { return false; }
#endif
		return true;
	};
#if WITH_EDITOR
	for (const int32 Id : {ChenghuaiBuild::StepStone, ChenghuaiBuild::Granite, ChenghuaiBuild::BankStone, ChenghuaiBuild::StoneKerb, ChenghuaiBuild::BlueStone, ChenghuaiBuild::FloorLarge, ChenghuaiBuild::FloorSmall, ChenghuaiBuild::GardenTile, ChenghuaiBuild::RedPost, ChenghuaiBuild::NanmuPost, ChenghuaiBuild::Huali})
	{
		if (Needed(PartComponent(Id)) && !CHA::ApplyCuts(Meshes, Id))
		{
			UE_LOG(LogMusee, Error, TEXT("Stale Aevum cuts for %s. Regenerate from the measured survey."), CHA::PartNames[Id]);
			return;
		}
	}
#endif
	for (UProceduralMeshComponent* Component : {Structure.Get(), Paving.Get(), GardenStone.Get(), Frame.Get(), Roof.Get(), Glass.Get(), Water.Get(), Guard.Get()})
	{
		if (Needed(Component)) { Component->ClearAllMeshSections(); }
	}
	// CreateMeshSection cooks every colliding section on every call. On a
	// commandlet build we can wait for the last nonempty section to cook
	// them together. Live components, guards and the water are unaffected.
	const auto IsSolid = [this](const UProceduralMeshComponent* C)
	{
		return C == Structure || C == Paving || C == GardenStone || C == Frame;
	};
	TMap<UProceduralMeshComponent*, int32> LastSolid;
	if (IsRunningCommandlet())
	{
		for (int32 p = 0; p < ChenghuaiBuild::PartCount; ++p)
		{
			UProceduralMeshComponent* C = PartComponent(p);
			if (Needed(C) && IsSolid(C) && !Meshes[p].M.Indices.IsEmpty())
			{
				LastSolid.Add(C, p);
			}
		}
	}
	for (int32 p = 0; p < ChenghuaiBuild::PartCount; ++p)
	{
		UProceduralMeshComponent* Component = PartComponent(p);
		if (Needed(Component))
		{
			const bool bCollision = IsSolid(Component) || Component == Guard;
			if (p == ChenghuaiBuild::BrickFine) { CHA::BrickArrises(Meshes[p].M, CHA::PartNames[p]); }
			const int32* Last = LastSolid.Find(Component);
			if (Last && p == *Last)
			{
				for (int32 Index = 0; Index < Component->GetNumSections(); ++Index)
				{
					FProcMeshSection* S = Component->GetProcMeshSection(Index);
					if (S && !S->ProcIndexBuffer.IsEmpty()) { S->bEnableCollision = true; }
				}
			}
			Meshes[p].M.Write(Component, CHA::SectionOf(p), bCollision && (!Last || p == *Last));
		}
	}
	if (Water) { ChenghuaiWater::BuildWater().Write(Water, 0, false); }
}

void AChenghuaiStructure::ApplyMaterials()
{
	UMaterialInterface* Last = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(TEXT("/Game/Museum/Materials/M_Plaster.M_Plaster"))).LoadSynchronous();
	for (int32 p = 0; p < ChenghuaiBuild::PartCount; ++p)
	{
		UMaterialInterface* M = PartMaterials.IsValidIndex(p) ? PartMaterials[p].LoadSynchronous() : nullptr;
		if (!M && Fallbacks.IsValidIndex(p)) { M = Fallbacks[p].LoadSynchronous(); }
		if (!M) { M = Last; }
		UProceduralMeshComponent* Component = PartComponent(p);
		if (Component && M) { Component->SetMaterial(CHA::SectionOf(p), M); }
	}
	if (Water)
	{
		UMaterialInterface* W = WaterMaterial.LoadSynchronous();
		if (!W) { W = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(TEXT("/Game/Museum/Materials/MI_Water_Garden.MI_Water_Garden"))).LoadSynchronous(); }
		if (W) { Water->SetMaterial(0, W); }
	}
}

void AChenghuaiStructure::PlaceLights()
{
	const TArray<ChenghuaiBuild::FChLight> L = ChenghuaiBuild::Lights();
	// A saved level may restore a shorter component array over the constructor's list. Resolve
	// appended default subobjects by their stable names before setting transforms and intensity.
	for (int32 i = Lamps.Num(); i < L.Num(); ++i)
	{
		const FName Name(*FString::Printf(TEXT("Lamp%03d"), i));
		URectLightComponent* Added = Cast<URectLightComponent>(GetDefaultSubobjectByName(Name));
		if (!ensure(Added)) { break; }
		Lamps.Add(Added);
	}
	for (int32 i = 0; i < Lamps.Num() && i < L.Num(); ++i)
	{
		URectLightComponent* Light = Lamps[i];
		if (!Light) { continue; }
		const ChenghuaiBuild::FChLight& S = L[i];
		Light->SetRelativeLocationAndRotation(S.Centre * MuseePlan::Cm, FRotationMatrix::MakeFromXY(S.Facing, S.Along).Rotator());
		Light->SetSourceWidth(S.Width * MuseePlan::Cm);
		Light->SetSourceHeight(S.Height * MuseePlan::Cm);
		const bool bLantern = S.bNight || S.Name.Contains(TEXT("lantern"));   // (11s: the hall's lanterns burn by day too)
		Light->SetBarnDoorAngle(S.bDaylit || bLantern ? 88.f : 60.f);
		Light->SetBarnDoorLength(S.bDaylit || bLantern ? 0.f : 3.f);
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetUseTemperature(true);
		Light->SetTemperature(S.bDaylit ? WindowKelvin : (bLantern ? 2500.f : LampKelvin));
		Light->SetLightColor(FLinearColor::White);
		Light->SetAttenuationRadius(S.bDaylit ? 900.f : 700.f);
		Light->SetCastShadows(S.bShadows);
		// No light shafts in the cases or the rooms (a fog elsewhere in the map scattered the case lamps into glowing cones).
		Light->SetVolumetricScatteringIntensity(0.f);
	}
	UpdateLights(0.6f);
}

void AChenghuaiStructure::UpdateLights(float Daylight)
{
	LastDaylight = Daylight;
	const TArray<ChenghuaiBuild::FChLight> L = ChenghuaiBuild::Lights();
	for (int32 i = 0; i < Lamps.Num() && i < L.Num(); ++i)
	{
		URectLightComponent* Light = Lamps[i];
		if (!Light) { continue; }
		const float Night = FMath::Clamp((0.25f - Daylight) / 0.2f, 0.f, 1.f);
		const float Level = L[i].bDaylit ? WindowScale * FMath::Clamp(Daylight, 0.f, 1.f) : (L[i].bNight ? LampScale * Night : LampScale);
		Light->SetIntensity(L[i].Lumens * Level);
		Light->SetVisibility(Level > 0.001f);
	}
}
